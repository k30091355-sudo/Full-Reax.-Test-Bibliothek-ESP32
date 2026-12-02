# lcdlib/sd/files.py
# Datei- und Ordnerfunktionen. Alle Pfade sind relativ zur SD-Karte:
#   sd.write("log.txt", "Hallo")  ->  /sd/log.txt
# Große Dateien werden stückweise gelesen (wenig RAM nötig).

import os

from .manager import path
from .config import CHUNK
from ..core.errors import report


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
    with open(path(name), "w"):
        pass
    return True


def write(name, data):
    """Datei (neu) schreiben. data: Text oder Bytes."""
    mode = "wb" if isinstance(data, (bytes, bytearray)) else "w"
    with open(path(name), mode) as f:
        f.write(data)
    return True


def append(name, data, newline=False):
    """Daten an eine Datei anhängen (Datei wird angelegt, falls nötig)."""
    mode = "ab" if isinstance(data, (bytes, bytearray)) else "a"
    with open(path(name), mode) as f:
        f.write(data)
        if newline:
            f.write(b"\n" if mode == "ab" else "\n")
    return True


def read(name, size=None, offset=0, binary=False):
    """Datei lesen. size=None: ganze Datei (Vorsicht bei großen Dateien!)."""
    if not exists(name):
        report("Datei '{}' nicht gefunden.".format(name))
        return None
    with open(path(name), "rb" if binary else "r") as f:
        if offset:
            f.seek(offset)
        return f.read() if size is None else f.read(size)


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
    with open(path(name), "rb") as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            n += chunk.count(b"\n")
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
    with open(path(src), "rb") as a, open(path(dst), "wb") as b:
        while True:
            chunk = a.read(CHUNK)
            if not chunk:
                break
            b.write(chunk)
    return True


def delete(name):
    """Datei löschen (Ordner: rmdir)."""
    try:
        os.remove(path(name))
        return True
    except OSError:
        report("Datei '{}' konnte nicht gelöscht werden.".format(name))
        return False


def rename(old, new):
    try:
        os.rename(path(old), path(new))
        return True
    except OSError:
        report("'{}' konnte nicht umbenannt werden.".format(old))
        return False


def listdir(folder="", details=False):
    """Inhalt eines Ordners. details=True: Liste von (name, ist_ordner, größe)."""
    p = path(folder)
    names = sorted(os.listdir(p))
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
            os.mkdir(path(cur))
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
