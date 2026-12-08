# lcdlib/sd/files.py
# Datei- und Ordnerfunktionen. Alle Pfade sind relativ zur SD-Karte:
#   sd.write("log.txt", "Hallo")  ->  /sd/log.txt
# Große Dateien werden stückweise gelesen (wenig RAM nötig).

import os

from .manager import path
from .config import CHUNK
from ..core.errors import report

_ERRNO = {
    2: "nicht gefunden (Ordner vorhanden?)",
    5: "Lese-/Schreibfehler – Karte und Verkabelung prüfen",
    13: "Zugriff verweigert",
    17: "existiert schon",
    19: "keine SD-Karte erreichbar",
    21: "ist ein Ordner",
    28: "SD-Karte ist voll",
    30: "Karte ist schreibgeschützt",
    39: "Ordner ist nicht leer",
}


def _fail(action, name, e):
    """OSError in eine verständliche Meldung übersetzen."""
    code = e.args[0] if e.args else None
    why = _ERRNO.get(code, "Fehler {}".format(e))
    return report("{} '{}' fehlgeschlagen: {}.\nSD-Karte richtig eingesteckt? Name richtig?"
                  .format(action, name, why))


def exists(name):
    try:
        os.stat(path(name))
        return True
    except OSError:
        return False


def is_dir(name):
    try:
        return (os.stat(path(name))[0] & 0x4000) != 0
    except OSError:
        return False


def size(name):
    try:
        return os.stat(path(name))[6]
    except OSError:
        return -1


def create(name, overwrite=False):
    """Leere Datei anlegen. Existiert sie schon, bleibt sie erhalten
    (außer overwrite=True)."""
    if exists(name) and not overwrite:
        return False
    try:
        with open(path(name), "w"):
            pass
    except OSError as e:
        return _fail("Anlegen von", name, e)
    return True


def write(name, data):
    """Datei (neu) schreiben. data: Text oder Bytes."""
    mode = "wb" if isinstance(data, (bytes, bytearray)) else "w"
    try:
        with open(path(name), mode) as f:
            f.write(data if mode == "wb" else str(data))
    except OSError as e:
        return _fail("Schreiben von", name, e)
    return True


def append(name, data, newline=False):
    """Daten an eine Datei anhängen (Datei wird angelegt, falls nötig)."""
    mode = "ab" if isinstance(data, (bytes, bytearray)) else "a"
    try:
        with open(path(name), mode) as f:
            f.write(data if mode == "ab" else str(data))
            if newline:
                f.write(b"\n" if mode == "ab" else "\n")
    except OSError as e:
        return _fail("Anhängen an", name, e)
    return True


def read(name, size=None, offset=0, binary=False):
    """Datei lesen. size=None: ganze Datei (Vorsicht bei großen Dateien!)."""
    if not exists(name):
        report("Datei '{}' nicht gefunden.".format(name))
        return None
    try:
        with open(path(name), "rb" if binary else "r") as f:
            if offset:
                f.seek(offset)
            return f.read() if size is None else f.read(size)
    except OSError as e:
        _fail("Lesen von", name, e)
        return None
    except MemoryError:
        report("Datei '{}' ist zu groß für den RAM.\n"
               "sd.read_lines() oder sd.read(name, size=...) verwenden.".format(name))
        return None


def read_lines(name, start=0, count=None):
    """Zeilen einzeln lesen (Generator, spart RAM).
        for zeile in sd.read_lines("log.txt"): ..."""
    if not exists(name):
        report("Datei '{}' nicht gefunden.".format(name))
        return
    n = 0
    with open(path(name), "r") as f:
        i = 0
        for line in f:
            if i >= start:
                yield line.rstrip("\r\n")
                n += 1
                if count is not None and n >= count:
                    break
            i += 1


def count_lines(name):
    n = 0
    try:
        with open(path(name), "rb") as f:
            while True:
                chunk = f.read(CHUNK)
                if not chunk:
                    break
                n += chunk.count(b"\n")
    except OSError as e:
        _fail("Lesen von", name, e)
        return 0
    return n


def tail(name, count=5):
    """Die letzten 'count' Zeilen (ohne die ganze Datei zu laden)."""
    out = []
    for line in read_lines(name):
        out.append(line)
        if len(out) > count:
            out.pop(0)
    return out


def copy(src, dst):
    if not exists(src):
        return report("Datei '{}' nicht gefunden.".format(src))
    try:
        with open(path(src), "rb") as a:
            with open(path(dst), "wb") as b:
                while True:
                    chunk = a.read(CHUNK)
                    if not chunk:
                        break
                    b.write(chunk)
    except OSError as e:
        return _fail("Kopieren nach", dst, e)
    return True


def delete(name):
    """Datei löschen (Ordner: rmdir)."""
    try:
        os.remove(path(name))
        return True
    except OSError as e:
        return _fail("Löschen von", name, e)


def rename(old, new):
    if not exists(old):
        return report("'{}' nicht gefunden.".format(old))
    if exists(new):
        return report("'{}' existiert schon.".format(new))
    try:
        os.rename(path(old), path(new))
        return True
    except OSError as e:
        return _fail("Umbenennen von", old, e)


def listdir(folder="", details=False):
    """Inhalt eines Ordners. details=True: Liste von (name, ist_ordner, größe)."""
    p = path(folder)
    try:
        names = sorted(os.listdir(p))
    except OSError as e:
        _fail("Lesen des Ordners", folder or "/", e)
        return []
    if not details:
        return names
    out = []
    for n in names:
        full = p.rstrip("/") + "/" + n
        st = os.stat(full)
        out.append((n, (st[0] & 0x4000) != 0, st[6]))
    return out


def mkdir(folder):
    """Ordner anlegen (auch verschachtelt: "a/b/c")."""
    parts = [x for x in str(folder).split("/") if x]
    cur = ""
    for part in parts:
        cur = cur + "/" + part if cur else part
        if not exists(cur):
            try:
                os.mkdir(path(cur))
            except OSError as e:
                return _fail("Anlegen des Ordners", cur, e)
    return True


def rmdir(folder, recursive=False):
    """Ordner löschen. recursive=True löscht auch den Inhalt."""
    if recursive:
        for n, d, _ in listdir(folder, True):
            sub = folder.rstrip("/") + "/" + n
            if d:
                rmdir(sub, True)
            else:
                os.remove(path(sub))
    try:
        os.rmdir(path(folder))
        return True
    except OSError:
        report("Ordner '{}' konnte nicht gelöscht werden (nicht leer?).".format(folder))
        return False
