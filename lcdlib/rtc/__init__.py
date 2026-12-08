# lcdlib.rtc – Uhrzeitmodul (DS3231, DS1307, PCF8563) am I²C-Bus.
#
#   from lcdlib import rtc
#
#   Die einfachsten Befehle (das Modul wird automatisch gesucht):
#   rtc.seth(14)                      # Stunde stellen
#   rtc.setm(30)                      # Minute stellen
#   rtc.sets(0)                       # Sekunde stellen
#   h = rtc.geth()                    # Stunde lesen  -> 14
#   m = rtc.getm()                    # Minute lesen  -> 30
#   s = rtc.gets()                    # Sekunde lesen -> 5
#
#   Weitere Befehle (optional):
#   rtc.init()                        # Modul suchen (am selben Bus wie das LCD)
#   print(rtc.now())                  # (2026, 12, 3, 14, 30, 5)
#   print(rtc.now_str())              # "03.12.2026 14:30:05"
#   rtc.set(2026, 12, 3, 14, 30)      # Uhr stellen
#   rtc.set_with_buttons()            # Uhr mit den Tasten am LCD stellen
#   rtc.sync_ntp()                    # Uhr aus dem Internet stellen (WLAN nötig)
#   print(rtc.temperature())          # nur DS3231
#
# Nach init() läuft auch die Systemuhr des ESP32 richtig: lcdlib.clock(),
# sd.log() und CSV-Dateien bekommen dann automatisch die richtige Zeit.
# Sommer-/Winterzeit wird automatisch umgestellt (EU-Regel).

from .. import state
from ..core.errors import report
from ..utils import timing
from . import calendar as cal

RESYNC_MS = 10 * 60 * 1000      # Systemuhr alle 10 Minuten nachstellen

_s = {"chip": None, "summer": True, "last_sync": None}


# ================================================================ Start
def init(sda=None, scl=None, chip=None, summer_time=True, sync=True, i2c=None):
    """Uhrzeitmodul starten.

    sda, scl      Pins; weglassen = derselbe Bus wie das LCD (sonst 21/22)
    chip          "DS3231", "DS1307" oder "PCF8563"; weglassen = automatisch
    summer_time   True: Sommerzeit automatisch (Deutschland/EU);
                  False: keine Umstellung, die Uhr zeigt, was gestellt wurde
    sync          True: Systemuhr des ESP32 nach dem Modul stellen"""
    from ..core.i2c import create_i2c, scan, hexaddr
    from . import chips
    deinit()
    if i2c is None:
        lcd = state.lcd
        if lcd is not None and sda in (None, lcd.config.sda) and scl in (None, lcd.config.scl):
            i2c = lcd.i2c
        else:
            try:
                i2c = create_i2c(21 if sda is None else sda, 22 if scl is None else scl)
            except Exception as e:
                return report("Uhrzeitmodul: {}".format(e))
    found = scan(i2c)
    if chip is not None:
        cls = chips.CHIPS.get(str(chip).upper())
        if cls is None:
            return report("Uhrzeitmodul '{}' unbekannt. Möglich: DS3231, DS1307, PCF8563."
                          .format(chip))
        c = cls(i2c)
        if c.address not in found:
            return report("Uhrzeitmodul {} nicht gefunden (Adresse {}).\n"
                          "Gefunden: {}".format(c.name, hexaddr(c.address),
                                                ", ".join(hexaddr(a) for a in found) or "nichts"))
    else:
        try:
            c = chips.detect(i2c, found)
        except OSError as e:
            return report("Uhrzeitmodul antwortet nicht richtig ({}).\n"
                          "Kabel SDA/SCL prüfen.".format(e))
        if c is None:
            return report("Kein Uhrzeitmodul gefunden (erwartet 0x68 oder 0x51).\n"
                          "Gefunden: {}\nVCC, GND, SDA, SCL prüfen.".format(
                              ", ".join(hexaddr(a) for a in found) or "nichts"))
    _s["chip"] = c
    _s["summer"] = bool(summer_time)
    _s["last_sync"] = None
    if lost_power():
        print("Uhrzeitmodul: Zeit ist ungültig (neu oder Knopfzelle leer).")
        print("Bitte stellen: rtc.set(...), rtc.set_with_buttons() oder rtc.sync_ntp()")
    elif sync:
        sync_system()
        _hook()
    return True


def deinit():
    _s["chip"] = None
    _s["last_sync"] = None
    hooks = state.buttons.hooks
    if _tick in hooks:
        hooks.remove(_tick)


def is_ready():
    return _s["chip"] is not None


def chip():
    """Name des Moduls ("DS3231", "DS1307", "PCF8563") oder None."""
    c = _s["chip"]
    return c.name if c else None


def _chip():
    """Treiber holen; beim ersten Mal wird das Modul automatisch gesucht."""
    if _s["chip"] is None:
        init()                  # meldet selbst, wenn nichts gefunden wird
    return _s["chip"]


def _hook():
    hooks = state.buttons.hooks
    if _tick not in hooks:
        hooks.append(_tick)


def _tick(now):
    """Läuft bei jeder Tastenabfrage: Systemuhr ab und zu nachstellen
    (Gangabweichung des ESP32 und Sommerzeit-Umstellung)."""
    last = _s["last_sync"]
    if _s["chip"] is not None and last is not None and timing.ticks_diff(now, last) >= RESYNC_MS:
        try:
            sync_system()
        except Exception:
            _s["last_sync"] = now


# ================================================================ Lesen
def _raw():
    c = _chip()
    if c is None:
        return None
    try:
        return c.read()
    except OSError as e:
        report("Uhrzeitmodul antwortet nicht ({}).\nKabel prüfen.".format(e))
        return None


def now():
    """Aktuelle Zeit (Jahr, Monat, Tag, Stunde, Minute, Sekunde) oder None."""
    t = _raw()
    if t is None:
        return None
    if cal.check(t):
        return t                            # ungültig (z. B. neues Modul): roh zurück
    return cal.standard_to_local(t) if _s["summer"] else t


def now_str(seconds=True):
    """Datum und Uhrzeit als Text: "03.12.2026 14:30:05"."""
    t = now()
    if t is None:
        return "--.--.---- --:--"
    return timing.date_str(t) + " " + timing.time_str(t, seconds)


def date_str():
    t = now()
    return timing.date_str(t) if t else "--.--.----"


def time_str(seconds=True):
    t = now()
    return timing.time_str(t, seconds) if t else "--:--"


def weekday():
    """0 = Montag ... 6 = Sonntag (oder None)."""
    t = now()
    return cal.weekday(t[0], t[1], t[2]) if t else None


def weekday_name(short=False):
    """"Mittwoch" (oder "MI" mit short=True)."""
    w = weekday()
    if w is None:
        return None
    return cal.WEEKDAYS[w] if short else cal.WEEKDAY_NAMES[w]


def is_summer_time():
    t = _raw()
    return bool(t and _s["summer"] and not cal.check(t) and cal.is_summer_time(t))


def lost_power():
    """True, wenn die Uhrzeit nicht stimmen kann (neues Modul, Knopfzelle leer)."""
    c = _chip()
    if c is None:
        return True
    try:
        if c.lost_power():
            return True
        return cal.check(c.read()) is not None
    except OSError:
        return True


def temperature():
    """Temperatur im Modul in °C (nur DS3231, sonst None)."""
    c = _chip()
    if c is None:
        return None
    if not c.has_temperature:
        report("Temperatur gibt es nur beim DS3231 (dieses Modul: {}).".format(c.name))
        return None
    return c.temperature()


# ================================================================ Einfach
def geth():
    """Stunde (0..23) lesen, z. B. h = rtc.geth()."""
    return _part(3)


def getm():
    """Minute (0..59) lesen, z. B. m = rtc.getm()."""
    return _part(4)


def gets():
    """Sekunde (0..59) lesen, z. B. s = rtc.gets()."""
    return _part(5)


def seth(hour):
    """Stunde stellen (0..23), z. B. rtc.seth(14). Minute und Sekunde bleiben."""
    return _set_part(3, hour, 23, "seth", "Stunde")


def setm(minute):
    """Minute stellen (0..59), z. B. rtc.setm(30)."""
    return _set_part(4, minute, 59, "setm", "Minute")


def sets(second):
    """Sekunde stellen (0..59), z. B. rtc.sets(0)."""
    return _set_part(5, second, 59, "sets", "Sekunde")


def _part(i):
    t = now()
    return t[i] if t else None


def _set_part(i, value, top, name, label):
    try:
        v = int(value)
    except (TypeError, ValueError):
        return report("rtc.{}(): {} als Zahl angeben, z. B. rtc.{}({}).".format(
            name, label, name, 12 if i == 3 else 30))
    if not 0 <= v <= top:
        return report("rtc.{}({}): {} muss 0 bis {} sein.".format(name, value, label, top))
    t = now()
    if t is None:
        return False
    if cal.check(t):                    # Modul neu: Datum noch Unsinn
        t = (2026, 1, 1, 0, 0, 0)
    t = list(t)
    t[i] = v
    return set(t)


# ================================================================ Stellen
def set(year, month=None, day=None, hour=0, minute=0, second=0):  # noqa: A001
    """Uhr stellen, Zeit wie auf der Wanduhr (Sommerzeit wird berücksichtigt).

    rtc.set(2026, 12, 3, 14, 30)           oder
    rtc.set((2026, 12, 3, 14, 30, 0))"""
    if isinstance(year, (tuple, list)):
        t = tuple(year) + (0,) * (6 - len(year))
    else:
        t = (year, month, day, hour, minute, second)
    try:
        t = tuple(int(v) for v in t[:6])
    except (TypeError, ValueError):
        return report("rtc.set(): nur Zahlen, z. B. rtc.set(2026, 12, 3, 14, 30).")
    err = cal.check(t)
    if err:
        return report("Uhrzeit ungültig: {}.\nBeispiel: rtc.set(2026, 12, 3, 14, 30)".format(err))
    c = _chip()
    if c is None:
        return False
    std = cal.local_to_standard(t) if _s["summer"] else t
    try:
        c.write(std, cal.weekday(std[0], std[1], std[2]))
    except OSError as e:
        return report("Uhrzeitmodul: Stellen fehlgeschlagen ({}).\nKabel SDA/SCL prüfen.".format(e))
    sync_system()
    _hook()
    return True


def set_with_buttons(title="UHR STELLEN"):
    """Datum und Uhrzeit mit den Tasten einstellen. True = gespeichert."""
    from .ui import SetClockScreen
    if _chip() is None:
        return False
    t = now()
    if t is None or cal.check(t) or t[0] < 2025:
        t = timing.localtime()
        if cal.check(t) or t[0] < 2025:
            t = (2026, 1, 1, 12, 0, 0)
    result = state.require_nav().run(SetClockScreen(t, title))
    if result is None:
        return False
    return set(result)


def sync_system():
    """Systemuhr des ESP32 nach dem Modul stellen (macht init() automatisch)."""
    t = now()
    _s["last_sync"] = timing.ticks_ms()
    if t is None or cal.check(t):
        return False
    try:
        import machine
        machine.RTC().datetime((t[0], t[1], t[2], cal.weekday(t[0], t[1], t[2]),
                                t[3], t[4], t[5], 0))
    except Exception:
        return False                    # z. B. am PC ohne RTC
    return True


def sync_ntp(utc_offset=1, host=None):
    """Uhr aus dem Internet stellen (vorher WLAN verbinden, z. B. mit
    transfer.connect(...)). utc_offset=1: Deutschland (MEZ); die Sommerzeit
    kommt automatisch dazu, wenn summer_time=True."""
    import time
    c = _chip()
    if c is None:
        return False
    try:
        import ntptime
        if host:
            ntptime.host = host
        g = time.gmtime(ntptime.time())
    except Exception as e:
        return report("Zeit aus dem Internet holen ging nicht ({}).\n"
                      "WLAN verbunden? transfer.connect(...)".format(e))
    std = cal.add_seconds((g[0], g[1], g[2], g[3], g[4], g[5]), int(utc_offset * 3600))
    local = cal.standard_to_local(std) if _s["summer"] else std
    return set(local)


def update(now=None):
    """Systemuhr nachstellen, falls fällig (läuft automatisch in Menüs,
    lcdlib.update() und lcdlib.sleep_ms())."""
    _tick(timing.ticks_ms() if now is None else now)
