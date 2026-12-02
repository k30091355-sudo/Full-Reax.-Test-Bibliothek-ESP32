# lcdlib/sd/manager.py
# SD-Karte starten, einhängen, Speicherplatz, formatieren.
#
# Auf dem ESP32 wird zuerst machine.SDCard (in MicroPython eingebaut)
# verwendet. Falls nicht vorhanden, der Treiber "sdcard.py" aus
# micropython-lib (mpremote mip install sdcard).
# Die Karte muss FAT/FAT32 formatiert sein.

import os

from .config import DEFAULTS
from ..core.errors import LCDError

state = {"mounted": False, "root": None, "card": None, "settings": dict(DEFAULTS)}


def _is_dir(path):
    try:
        return (os.stat(path)[0] & 0x4000) != 0
    except OSError:
        return False


def init(sck=None, miso=None, mosi=None, cs=None, mount=None, freq=None, slot=None,
         folder=None):
    """SD-Karte starten und unter /sd einhängen.

    folder="pfad": Statt einer SD-Karte einen Ordner verwenden (z. B. den
                   internen Flash: sd.init(folder="/daten")). Praktisch zum
                   Testen ohne Karte.
    Gibt True zurück oder löst einen verständlichen Fehler aus."""
    s = state["settings"]
    for k, v in (("sck", sck), ("miso", miso), ("mosi", mosi), ("cs", cs),
                 ("mount", mount), ("freq", freq), ("slot", slot)):
        if v is not None:
            s[k] = v
    if folder is not None:
        if not _is_dir(folder):
            os.mkdir(folder)
        state["root"] = folder.rstrip("/") or "/"
        state["mounted"] = True
        state["card"] = None
        return True
    if state["mounted"] and state["card"] is not None:
        return True
    card = _open_card(s)
    try:
        os.mount(card, s["mount"])
    except OSError as e:
        raise LCDError("SD-Karte konnte nicht eingehängt werden ({}).\n"
                       "Ist sie FAT32-formatiert?".format(e))
    state["card"] = card
    state["root"] = s["mount"]
    state["mounted"] = True
    return True


def _open_card(s):
    from machine import Pin
    errors = []
    try:
        from machine import SDCard
        return SDCard(slot=s["slot"], sck=Pin(s["sck"]), miso=Pin(s["miso"]),
                      mosi=Pin(s["mosi"]), cs=Pin(s["cs"]), freq=s["freq"])
    except Exception as e:
        errors.append("machine.SDCard: {}".format(e))
    try:
        import sdcard
        from machine import SPI
        spi = SPI(1, sck=Pin(s["sck"]), mosi=Pin(s["mosi"]), miso=Pin(s["miso"]))
        return sdcard.SDCard(spi, Pin(s["cs"]), baudrate=s["freq"])
    except Exception as e:
        errors.append("sdcard.py: {}".format(e))
    raise LCDError("Keine SD-Karte gefunden.\nPins prüfen (CS={}, SCK={}, MOSI={}, MISO={}).\n{}".format(
        s["cs"], s["sck"], s["mosi"], s["miso"], "\n".join(errors)))


def deinit():
    """SD-Karte aushängen (vor dem Herausziehen!)."""
    if state["card"] is not None:
        try:
            os.umount(state["root"])
        except Exception:
            pass
        try:
            state["card"].deinit()
        except Exception:
            pass
    state["card"] = None
    state["mounted"] = False
    state["root"] = None


def is_mounted():
    return state["mounted"]


def root():
    if not state["mounted"]:
        raise LCDError("SD-Karte nicht gestartet. Zuerst sd.init() aufrufen.")
    return state["root"]


def path(name=""):
    """Pfad auf der Karte: path("daten.csv") -> "/sd/daten.csv"."""
    r = root()
    name = str(name)
    if name.startswith(r + "/") or name == r:
        return name
    name = name.lstrip("/")
    if not name:
        return r
    return (r if r.endswith("/") else r + "/") + name


def info():
    """Speicherplatz: {"total": Bytes, "free": Bytes, "used": Bytes, "percent": %}"""
    st = os.statvfs(root())
    total = st[0] * st[2]
    free = st[0] * st[3]
    used = total - free
    return {"total": total, "free": free, "used": used,
            "percent": int(used * 100 / total) if total else 0}


def format_size(n):
    """Bytes lesbar: 1536 -> "1.5 KB"."""
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            if unit == "B":
                return "{} B".format(n)
            return "{:.1f} {}".format(n, unit)
        n /= 1024


def format(confirm=None):
    """SD-Karte formatieren (FAT). ALLE DATEN WERDEN GELÖSCHT!

    Sicherheitsabfrage:
      - confirm="JA"  -> ohne Rückfrage
      - sonst wird (falls das LCD läuft) auf dem LCD gefragt.
    Gibt True zurück, wenn formatiert wurde."""
    if confirm != "JA":
        from .. import state as lstate
        if lstate.lcd is None:
            print('Formatieren abgebrochen: sd.format(confirm="JA") verwenden.')
            return False
        from ..ui.widgets import confirm as ask
        if not ask("SD FORMATIEREN?", default=False):
            return False
        if not ask("ALLES LÖSCHEN?", default=False):
            return False
    card = state["card"]
    if card is None:
        raise LCDError("Formatieren nur mit echter SD-Karte möglich.")
    r = state["root"]
    try:
        os.umount(r)
    except Exception:
        pass
    os.VfsFat.mkfs(card)
    os.mount(card, r)
    return True
