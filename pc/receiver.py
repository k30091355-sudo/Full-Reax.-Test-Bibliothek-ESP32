#!/usr/bin/env python3
"""
receiver.py – Empfängt Messdaten vom ESP32 (lcdlib.transfer) über WLAN und
speichert sie in einer CSV-Datei, die man direkt mit Excel öffnen kann.

Starten (Windows CMD, im Ordner pc):
    python receiver.py

Das Programm läuft dauerhaft und wartet auf Daten. Beenden mit Strg+C.

Optionen:
    --port 5000                 TCP-Port (wie in transfer.send(port=...))
    --file messdaten.csv        Ziel-Datei
    --columns "Datum,Uhrzeit,Temperatur,Luftfeuchtigkeit,Spannung"
                                feste Spaltenreihenfolge (A, B, C, ...)
    --config receiver_config.json   Einstellungen aus Datei
    --delimiter ";"             Trennzeichen (";" passt zu deutschem Excel)
    --decimal ","               Dezimalzeichen ("," für deutsches Excel)
    --add-new-columns           unbekannte Werte als neue Spalten anhängen

Spaltennamen "Datum", "Uhrzeit" und "Gerät" werden automatisch gefüllt.
Benötigt nur Python 3 (keine Zusatzpakete).
"""

import argparse
import csv
import datetime
import json
import os
import socket
import sys
import threading

AUTO_COLUMNS = ("Datum", "Uhrzeit", "Gerät", "IP")
MAX_LINE = 64 * 1024          # längere Zeilen werden abgelehnt (Speicherschutz)
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def safe_text(text):
    """Schutz vor Excel-Formel-Injektion: Text, der mit = + - @ beginnt und
    keine Zahl ist, bekommt ein ' davor (Excel zeigt ihn dann als Text)."""
    text = str(text)
    if text.startswith(_FORMULA_START):
        try:
            float(text.replace(",", "."))
            return text
        except ValueError:
            return "'" + text
    return text

DEFAULTS = {
    "host": "0.0.0.0",
    "port": 5000,
    "file": "messdaten.csv",
    "columns": None,             # None = aus dem ersten Datensatz
    "delimiter": ";",
    "decimal": ",",
    "add_new_columns": False,
    "date_format": "%d.%m.%Y",
    "time_format": "%H:%M:%S",
}


class CsvStore:
    def __init__(self, cfg):
        self.cfg = cfg
        self.path = cfg["file"]
        self.lock = threading.Lock()
        self.columns = list(cfg["columns"]) if cfg["columns"] else None
        if os.path.exists(self.path) and os.path.getsize(self.path) > 0:
            # vorhandene Datei weiterführen: Kopfzeile übernehmen
            with open(self.path, newline="", encoding="utf-8-sig") as f:
                header = next(csv.reader(f, delimiter=cfg["delimiter"]), None)
            if header:
                if self.columns and header != self.columns:
                    print("Hinweis: Datei hat andere Spalten. Verwende die Spalten der Datei.")
                self.columns = header

    def _format(self, v):
        if isinstance(v, bool):
            return "1" if v else "0"
        if isinstance(v, float):
            s = repr(v)
            return s.replace(".", self.cfg["decimal"])
        if v is None:
            return ""
        if isinstance(v, (list, dict)):
            v = json.dumps(v, ensure_ascii=False)
        return safe_text(v)

    def _write_header(self, columns):
        with open(self.path, "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f, delimiter=self.cfg["delimiter"]).writerow(columns)

    def _rewrite_with_columns(self, new_columns):
        rows = []
        if os.path.exists(self.path):
            with open(self.path, newline="", encoding="utf-8-sig") as f:
                rows = list(csv.reader(f, delimiter=self.cfg["delimiter"]))[1:]
        with open(self.path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=self.cfg["delimiter"])
            w.writerow(new_columns)
            for r in rows:
                w.writerow(r + [""] * (len(new_columns) - len(r)))
        self.columns = new_columns

    def add(self, message, peer_ip):
        if not isinstance(message, dict):
            raise ValueError("Nachricht muss ein JSON-Objekt sein")
        data = message.get("data", {})
        if not isinstance(data, dict):
            raise ValueError('"data" muss ein Objekt {Name: Wert} sein')
        keys = message.get("keys") or list(data.keys())
        if not isinstance(keys, list):
            raise ValueError('"keys" muss eine Liste sein')
        keys = [safe_text(k) for k in keys if isinstance(k, str) and k in data]
        data = dict((safe_text(k), v) for k, v in data.items())
        now = datetime.datetime.now()
        auto = {
            "Datum": now.strftime(self.cfg["date_format"]),
            "Uhrzeit": now.strftime(self.cfg["time_format"]),
            "Gerät": safe_text(message.get("device", "")),
            "IP": peer_ip,
        }
        with self.lock:
            if self.columns is None:
                self.columns = ["Datum", "Uhrzeit"] + [k for k in keys if k not in AUTO_COLUMNS]
                self._write_header(self.columns)
            elif not os.path.exists(self.path) or os.path.getsize(self.path) == 0:
                self._write_header(self.columns)
            unknown = [k for k in keys if k not in self.columns and k not in AUTO_COLUMNS]
            if unknown:
                if self.cfg["add_new_columns"]:
                    self._rewrite_with_columns(self.columns + unknown)
                else:
                    print("Hinweis: Werte ohne Spalte werden ignoriert:", ", ".join(unknown))
            row = []
            for col in self.columns:
                if col in data:
                    row.append(self._format(data[col]))
                elif col in auto:
                    row.append(auto[col])
                else:
                    row.append("")
            with open(self.path, "a", newline="", encoding="utf-8-sig") as f:
                csv.writer(f, delimiter=self.cfg["delimiter"]).writerow(row)
        return row


def handle_client(conn, addr, store, verbose=True):
    with conn:
        conn.settimeout(10)
        buf = b""
        try:
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                buf += chunk
                if b"\n" not in buf and len(buf) > MAX_LINE:
                    conn.sendall(b"ERR\n")
                    print("Zu lange Daten von {} – Verbindung getrennt.".format(addr[0]))
                    break
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    if not line.strip():
                        continue
                    try:
                        msg = json.loads(line.decode("utf-8"))
                        row = store.add(msg, addr[0])
                        conn.sendall(b"OK\n")
                        if verbose:
                            print("{}  {}".format(addr[0], " | ".join(row)))
                    except (ValueError, KeyError, TypeError, AttributeError) as e:
                        conn.sendall(b"ERR\n")
                        print("Ungültige Daten von {}: {}".format(addr[0], e))
        except socket.timeout:
            pass
        except OSError as e:
            print("Verbindungsfehler {}: {}".format(addr[0], e))


def local_ips():
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))     # sendet nichts, ermittelt nur die Route
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    return sorted(ips)


def make_server(cfg):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((cfg["host"], cfg["port"]))
    srv.listen(5)
    return srv


def serve(cfg, stop_event=None, ready_event=None, verbose=True):
    store = CsvStore(cfg)
    srv = make_server(cfg)
    srv.settimeout(0.5)
    if ready_event:
        ready_event.set()
    if verbose:
        print("Empfänger läuft. Port {}  Datei: {}".format(cfg["port"], os.path.abspath(cfg["file"])))
        for ip in local_ips():
            print("Im ESP32-Programm verwenden:  ip=\"{}\", port={}".format(ip, cfg["port"]))
        print("Warte auf Daten ... (Beenden mit Strg+C)")
    try:
        while stop_event is None or not stop_event.is_set():
            try:
                conn, addr = srv.accept()
            except socket.timeout:
                continue
            t = threading.Thread(target=handle_client, args=(conn, addr, store, verbose), daemon=True)
            t.start()
    finally:
        srv.close()


def load_config(argv=None):
    p = argparse.ArgumentParser(description="Empfänger für lcdlib.transfer (ESP32 -> CSV/Excel)")
    p.add_argument("--config", help="JSON-Datei mit Einstellungen")
    p.add_argument("--host")
    p.add_argument("--port", type=int)
    p.add_argument("--file")
    p.add_argument("--columns", help="Spalten, mit Komma getrennt")
    p.add_argument("--delimiter")
    p.add_argument("--decimal")
    p.add_argument("--add-new-columns", action="store_true", default=None)
    a = p.parse_args(argv)
    cfg = dict(DEFAULTS)
    if a.config:
        with open(a.config, encoding="utf-8") as f:
            cfg.update(json.load(f))
    for key in ("host", "port", "file", "delimiter", "decimal", "add_new_columns"):
        v = getattr(a, key)
        if v is not None:
            cfg[key] = v
    if a.columns:
        cfg["columns"] = [c.strip() for c in a.columns.split(",") if c.strip()]
    return cfg


def main(argv=None):
    cfg = load_config(argv)
    try:
        serve(cfg)
    except KeyboardInterrupt:
        print("\nBeendet.")
    except OSError as e:
        print("Fehler: {} (Port {} schon belegt?)".format(e, cfg["port"]))
        sys.exit(1)


if __name__ == "__main__":
    main()
