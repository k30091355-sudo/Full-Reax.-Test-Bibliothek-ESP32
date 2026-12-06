# lcdlib/lists.py
# Listen, die dauerhaft gespeichert bleiben (auch ohne Strom), und per WLAN
# an Excel gesendet werden können – jede Liste wird dort eine Spalte.
#
#   zeiten = lcdlib.Liste("Reaktionszeit")
#   zeiten.add(253)                 # wird sofort gespeichert
#   print(zeiten.values())          # [253, ...]
#   lcdlib.send_lists()             # alle Listen an Excel (Spalte je Liste)
#
# Speicherort: mit sd.init(...) auf der SD-Karte (bzw. im sd-Ordner),
# sonst im Flash des ESP32. Jeweils im Unterordner "listen".
# Jede Liste ist eine Textdatei: 1. Zeile = Name, danach ein Wert pro Zeile.

import os
import sys

from .core.errors import report

FOLDER = "listen"
_cfg = {"folder": None}          # fester Ordner (nur für Tests/Sonderfälle)
_UMLAUTE = {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}


def folder():
    """Ordner, in dem die Listen liegen."""
    if _cfg["folder"]:
        return _cfg["folder"]
    # Nur nachsehen, ob das SD-Modul schon geladen ist (sd.init wurde
    # aufgerufen) – nicht selbst importieren, das würde unnötig RAM kosten.
    manager = sys.modules.get(__name__.rsplit(".", 1)[0] + ".sd.manager")
    if manager is not None and manager.state["mounted"]:
        return manager.path(FOLDER)
    return "/" + FOLDER


def set_folder(path):
    """Anderen Ordner für die Listen festlegen (None = automatisch)."""
    _cfg["folder"] = path


def _ensure_folder():
    f = folder()
    part = ""
    for p in f.strip("/").split("/"):
        part += "/" + p
        try:
            os.mkdir(part)
        except OSError:
            pass
    return f


def _filename(name):
    s = ""
    for ch in name:
        ch = _UMLAUTE.get(ch, ch)
        for c in ch:
            s += c if (c.isalpha() and ord(c) < 128) or c.isdigit() or c in "-_" else "_"
    return (s or "liste") + ".txt"


def _value(text):
    """Text aus der Datei zurück in eine Zahl wandeln (wenn möglich)."""
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return text


def _clean_text(v):
    return str(v).replace("\r", " ").replace("\n", " ")


class Liste:
    """Liste mit Werten, die dauerhaft gespeichert wird."""

    def __init__(self, name):
        name = _clean_text(name).strip()
        if not name:
            report("Liste(): Bitte einen Namen angeben, z. B. Liste(\"Zeiten\").")
            name = "Liste"
        self.name = name
        base = _ensure_folder() + "/" + _filename(name)[:-4]
        self._count = None
        n = 1
        while True:
            self.file = base + (".txt" if n == 1 else "_{}.txt".format(n))
            h = _header(self.file)
            if h is None:               # neue Liste
                self._write_header()
                break
            if h == name:               # gespeicherte Liste weiterbenutzen
                break
            n += 1                      # anderer Name, gleicher Dateiname

    def _ensure_file(self):
        try:
            os.stat(self.file)
        except OSError:                 # z. B. nach delete()
            self._write_header()

    def _write_header(self):
        with open(self.file, "w") as f:
            f.write(self.name + "\n")
        self._count = 0

    # ------------------------------------------------------ Schreiben
    def add(self, value):
        """Wert hinten anhängen und sofort speichern."""
        if isinstance(value, (list, tuple)):
            for v in value:
                self.add(v)
            return True
        if isinstance(value, bool):
            value = int(value)
        if self._count == 0:
            self._ensure_file()
        try:
            with open(self.file, "a") as f:
                f.write(_clean_text(value) + "\n")
        except OSError as e:
            return report("Liste '{}': Speichern fehlgeschlagen ({}).\n"
                          "Speicher voll?".format(self.name, e))
        if self._count is not None:
            self._count += 1
        return True

    append = add

    def clear(self):
        """Alle Werte löschen (die Liste selbst bleibt)."""
        self._write_header()

    def delete(self):
        """Liste samt Datei löschen."""
        try:
            os.remove(self.file)
        except OSError:
            pass
        self._count = 0

    # ------------------------------------------------------ Lesen
    def __iter__(self):
        """Werte einzeln lesen (spart Speicher): for v in liste: ..."""
        try:
            f = open(self.file, "r")
        except OSError:
            return
        with f:
            first = True
            for line in f:
                if first:
                    first = False
                    continue
                line = line.rstrip("\r\n")
                if line:
                    yield _value(line)

    def values(self):
        """Alle Werte als normale Python-Liste."""
        return [v for v in self]

    def count(self):
        """Anzahl der Werte."""
        if self._count is None:
            n = 0
            for _ in self:
                n += 1
            self._count = n
        return self._count

    def __len__(self):
        return self.count()

    def __getitem__(self, i):
        n = self.count()
        if i < 0:
            i += n
        if not 0 <= i < n:
            raise IndexError("Liste '{}' hat nur {} Werte".format(self.name, n))
        for k, v in enumerate(self):
            if k == i:
                return v

    def last(self, n=1):
        """Die letzten n Werte als Liste."""
        out = []
        for v in self:
            out.append(v)
            if len(out) > n:
                out.pop(0)
        return out

    def _numbers(self):
        for v in self:
            if isinstance(v, (int, float)):
                yield v

    def min(self):
        m = None
        for v in self._numbers():
            if m is None or v < m:
                m = v
        return m

    def max(self):
        m = None
        for v in self._numbers():
            if m is None or v > m:
                m = v
        return m

    def sum(self):
        s = 0
        for v in self._numbers():
            s += v
        return s

    def average(self):
        """Durchschnitt (None, wenn leer)."""
        s, n = 0, 0
        for v in self._numbers():
            s += v
            n += 1
        return s / n if n else None

    def __repr__(self):
        return "Liste({!r}, {} Werte)".format(self.name, self.count())


def _header(path):
    try:
        with open(path, "r") as f:
            return f.readline().rstrip("\r\n")
    except OSError:
        return None


def names():
    """Namen aller gespeicherten Listen."""
    f = folder()
    try:
        files = sorted(os.listdir(f))
    except OSError:
        return []
    out = []
    for fn in files:
        if fn.endswith(".txt"):
            h = _header(f + "/" + fn)
            if h:
                out.append(h)
    return out


def all_lists():
    return [Liste(n) for n in names()]


def send(ip=None, port=None, lists=None, show=True, chunk=100):
    """Listen per WLAN an den PC (receiver.py) senden. Jede Liste wird in
    Excel eine eigene Spalte (Datei listen.csv).

    lists: None = alle gespeicherten Listen, sonst Liste von Liste-Objekten
           oder Namen. Gibt True/False zurück."""
    import json
    from .transfer import client
    if lists is None:
        lists = all_lists()
    else:
        lists = [l if isinstance(l, Liste) else Liste(l) for l in lists]
    lcd = None
    if show:
        from . import state
        lcd = state.lcd
    if not lists:
        if lcd:
            _msg("KEINE LISTEN")
        client.last_error[0] = "Keine Listen gespeichert"
        print("Transfer:", client.last_error[0])
        return False
    if lcd:
        lcd.clear()
        lcd.print_center(0, "SENDE LISTEN ...")
    dev = client._cfg["device"]
    total = [0]

    def lines():
        for l in lists:
            buf = []
            for v in l:
                buf.append(client._clean(v))
                if len(buf) >= chunk:
                    total[0] += len(buf)
                    yield {"device": dev, "type": "list", "name": l.name, "values": buf}
                    buf = []
            total[0] += len(buf)
            yield {"device": dev, "type": "list", "name": l.name, "values": buf}
        yield {"device": dev, "type": "lists_done", "names": [l.name for l in lists]}

    ok = client.session(ip, port, (json.dumps(m) for m in lines()))
    if lcd:
        if ok:
            _msg("GESENDET\n{} Listen\n{} Werte".format(len(lists), total[0]))
        else:
            _msg("SENDEFEHLER")
    return ok


def _msg(text):
    import lcdlib
    lcdlib.message(text, 1.5)
