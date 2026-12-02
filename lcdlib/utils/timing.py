# lcdlib/utils/timing.py
# Zeitfunktionen, die auf MicroPython (ESP32) und am PC (Tests/Simulator)
# gleich funktionieren. Alle Module rufen timing.ticks_ms() usw. über das
# Modul auf, damit Tests die Uhr ersetzen können.

import time as _time

if hasattr(_time, "ticks_ms"):
    # MicroPython
    def ticks_ms():
        return _time.ticks_ms()

    def ticks_diff(a, b):
        return _time.ticks_diff(a, b)

    def sleep_ms(ms):
        _time.sleep_ms(int(ms))

else:
    # CPython (PC)
    def ticks_ms():
        return int(_time.monotonic() * 1000)

    def ticks_diff(a, b):
        return a - b

    def sleep_ms(ms):
        _time.sleep(ms / 1000)


def localtime():
    """(Jahr, Monat, Tag, Stunde, Minute, Sekunde) der Systemuhr."""
    t = _time.localtime()
    return (t[0], t[1], t[2], t[3], t[4], t[5])


def two(n):
    """Zahl zweistellig mit führender Null."""
    n = int(n)
    return ("0" + str(n)) if 0 <= n < 10 else str(n)


def date_str(t=None):
    """Datum als TT.MM.JJJJ."""
    t = t or localtime()
    return two(t[2]) + "." + two(t[1]) + "." + str(t[0])


def time_str(t=None, seconds=True):
    """Uhrzeit als HH:MM:SS (oder HH:MM)."""
    t = t or localtime()
    s = two(t[3]) + ":" + two(t[4])
    if seconds:
        s += ":" + two(t[5])
    return s
