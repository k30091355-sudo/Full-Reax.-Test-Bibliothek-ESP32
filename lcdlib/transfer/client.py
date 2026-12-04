# lcdlib/transfer/client.py
# Messdaten per WLAN (TCP) an den Computer senden.
#
# Protokoll (eine Zeile JSON pro Datensatz, endet mit '\n'):
#   {"device": "ESP32", "keys": ["Temperatur", ...], "data": {...}}
# Der Empfänger (pc/receiver.py) antwortet mit "OK\n".
# "keys" hält die Reihenfolge der Werte fest (für die CSV-Spalten).

import json

from ..utils import timing

try:
    import socket
except ImportError:      # ältere MicroPython-Versionen
    import usocket as socket

_cfg = {"ip": None, "port": 5000, "device": "ESP32", "timeout": 5}
last_error = [None]


def configure(ip=None, port=None, device=None, timeout=None):
    """Standardziel festlegen, damit send() ohne ip/port auskommt."""
    if ip is not None:
        _cfg["ip"] = ip
    if port is not None:
        _cfg["port"] = int(port)
    if device is not None:
        _cfg["device"] = device
    if timeout is not None:
        _cfg["timeout"] = timeout


def _normalize(data):
    """dict oder Liste von (name, wert) -> (keys, dict)."""
    if isinstance(data, dict):
        keys = list(data.keys())
        return keys, data
    keys = []
    d = {}
    for k, v in data:
        keys.append(k)
        d[k] = v
    return keys, d


def _clean(v):
    """Werte JSON-tauglich machen: nan/inf (z. B. Sensorfehler) -> None,
    Bytes -> Text, alles Unbekannte -> Text."""
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        if v != v or v in (float("inf"), float("-inf")):
            return None
        return v
    if isinstance(v, (bytes, bytearray)):
        try:
            return bytes(v).decode()
        except Exception:
            return repr(v)
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    return str(v)


def send(ip=None, port=None, data=None, device=None, timeout=None, **values):
    """Datensatz an den Computer senden. Gibt True/False zurück.

    Beispiel:
        lcdlib.transfer.send(ip="192.168.178.50", port=5000,
                             data={"Temperatur": 22.5, "Luftfeuchtigkeit": 48})
    Die Werte können auch direkt angegeben werden:
        lcdlib.transfer.send(Temperatur=22.5)"""
    ip = ip or _cfg["ip"]
    port = port or _cfg["port"]
    if not ip:
        last_error[0] = "Keine Ziel-IP. transfer.configure(ip=...) oder send(ip=...)"
        print("Transfer:", last_error[0])
        return False
    if data is None:
        data = {}
    try:
        keys, d = _normalize(data)
    except (TypeError, ValueError):
        last_error[0] = "data muss ein dict oder eine Liste von (Name, Wert) sein"
        print("Transfer:", last_error[0])
        return False
    for k in values:
        keys.append(k)
        d[k] = values[k]
    try:
        keys = [str(k) for k in keys]
        d = dict((str(k), _clean(d[k])) for k in d)
        msg = {"device": device or _cfg["device"], "keys": keys, "data": d}
        line = json.dumps(msg)
    except Exception as e:
        last_error[0] = "Daten nicht sendbar: {}".format(e)
        print("Transfer:", last_error[0])
        return False
    return session(ip, port, [line], timeout)


def session(ip, port, lines, timeout=None):
    """Mehrere JSON-Zeilen über eine Verbindung senden, nach jeder Zeile
    auf "OK" warten. Gibt True/False zurück."""
    ip = ip or _cfg["ip"]
    port = port or _cfg["port"]
    if not ip:
        last_error[0] = "Keine Ziel-IP. transfer.configure(ip=...) oder send(ip=...)"
        print("Transfer:", last_error[0])
        return False
    s = None
    try:
        addr = socket.getaddrinfo(ip, port)[0][-1]
        s = socket.socket()
        s.settimeout(timeout or _cfg["timeout"])
        s.connect(addr)
        for line in lines:
            data = (line + "\n").encode()
            if hasattr(s, "sendall"):
                s.sendall(data)
            else:
                s.write(data)
            reply = s.recv(16)
            if not reply.startswith(b"OK"):
                last_error[0] = "Antwort: " + repr(reply)
                return False
        last_error[0] = None
        return True
    except Exception as e:
        last_error[0] = "Senden fehlgeschlagen ({}:{}): {}".format(ip, port, e)
        print("Transfer:", last_error[0])
        return False
    finally:
        if s is not None:
            try:
                s.close()
            except Exception:
                pass


def get_last_error():
    return last_error[0]


class AutoSender:
    """Sendet automatisch alle 'interval_s' Sekunden.
        auto = lcdlib.transfer.auto(10, lambda: {"Temperatur": messen()})
        while True:
            auto.update()       # nicht blockierend
    """

    def __init__(self, interval_s, data_func, ip=None, port=None, on_result=None):
        self.interval_ms = int(interval_s * 1000)
        self.data_func = data_func
        self.ip = ip
        self.port = port
        self.on_result = on_result
        self.last = None
        self.sent = 0
        self.failed = 0
        self.enabled = True

    def send_now(self):
        ok = send(self.ip, self.port, self.data_func())
        if ok:
            self.sent += 1
        else:
            self.failed += 1
        if self.on_result:
            self.on_result(ok)
        return ok

    def update(self):
        """Sendet, wenn das Intervall abgelaufen ist. Gibt True/False zurück,
        wenn gesendet wurde, sonst None."""
        if not self.enabled:
            return None
        now = timing.ticks_ms()
        if self.last is None or timing.ticks_diff(now, self.last) >= self.interval_ms:
            self.last = now
            return self.send_now()
        return None

    def stop(self):
        self.enabled = False

    def start(self):
        self.enabled = True


def auto(interval_s, data_func, ip=None, port=None, on_result=None):
    return AutoSender(interval_s, data_func, ip, port, on_result)


def send_on_button(button, data_func, ip=None, port=None, show=True):
    """Bei Druck auf 'button' Daten senden (z. B. "ok").
    Funktioniert, solange lcdlib.update() oder ein Menü läuft."""
    import lcdlib

    def handler():
        ok = send(ip, port, data_func())
        if show and lcdlib.state.lcd:
            lcdlib.message("GESENDET" if ok else "SENDEFEHLER", 1)
    lcdlib.on_button(button, handler)
