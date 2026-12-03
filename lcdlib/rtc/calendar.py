# lcdlib/rtc/calendar.py
# Rechnen mit Datum und Uhrzeit, ohne die Bibliothek "datetime" (fehlt in
# MicroPython). Eine Zeit ist immer ein Tupel
#   (Jahr, Monat, Tag, Stunde, Minute, Sekunde)
# Sekundenzahlen zählen ab 01.01.2000 00:00:00 (wie die ESP32-Systemuhr).

WEEKDAYS = ("MO", "DI", "MI", "DO", "FR", "SA", "SO")
WEEKDAY_NAMES = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag",
                 "Samstag", "Sonntag")
_DAYS_2000 = 10957          # Tage von 1970-01-01 bis 2000-01-01


def is_leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def days_in_month(y, m):
    if m == 2:
        return 29 if is_leap(y) else 28
    return 30 if m in (4, 6, 9, 11) else 31


def days_from_civil(y, m, d):
    """Datum -> Tage seit 01.01.1970 (Verfahren nach H. Hinnant)."""
    if m <= 2:
        y -= 1
    era = y // 400
    yoe = y - era * 400
    mp = (m + 9) % 12
    doy = (153 * mp + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


def civil_from_days(z):
    """Tage seit 01.01.1970 -> (Jahr, Monat, Tag)."""
    z += 719468
    era = z // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + 3 if mp < 10 else mp - 9
    if m <= 2:
        y += 1
    return (y, m, d)


def weekday(y, m, d):
    """0 = Montag ... 6 = Sonntag."""
    return (days_from_civil(y, m, d) + 3) % 7


def to_seconds(t):
    """Zeit-Tupel -> Sekunden seit 01.01.2000."""
    days = days_from_civil(t[0], t[1], t[2]) - _DAYS_2000
    return days * 86400 + t[3] * 3600 + t[4] * 60 + t[5]


def from_seconds(s):
    """Sekunden seit 01.01.2000 -> Zeit-Tupel."""
    days, rest = divmod(int(s), 86400)
    y, m, d = civil_from_days(days + _DAYS_2000)
    return (y, m, d, rest // 3600, rest // 60 % 60, rest % 60)


def add_seconds(t, s):
    return from_seconds(to_seconds(t) + s)


def check(t):
    """Fehlertext, wenn das Zeit-Tupel ungültig ist, sonst None."""
    if len(t) < 6:
        return "6 Zahlen nötig: (Jahr, Monat, Tag, Stunde, Minute, Sekunde)"
    y, m, d, h, mi, s = [int(v) for v in t[:6]]
    if not 2000 <= y <= 2099:
        return "Jahr {} (erlaubt 2000 bis 2099)".format(y)
    if not 1 <= m <= 12:
        return "Monat {} (erlaubt 1 bis 12)".format(m)
    if not 1 <= d <= days_in_month(y, m):
        return "Tag {} (der {}. Monat hat {} Tage)".format(d, m, days_in_month(y, m))
    if not 0 <= h <= 23:
        return "Stunde {} (erlaubt 0 bis 23)".format(h)
    if not 0 <= mi <= 59:
        return "Minute {} (erlaubt 0 bis 59)".format(mi)
    if not 0 <= s <= 59:
        return "Sekunde {} (erlaubt 0 bis 59)".format(s)
    return None


def last_sunday(y, m):
    """Tag des letzten Sonntags im Monat."""
    d = days_in_month(y, m)
    return d - (weekday(y, m, d) + 1) % 7


def is_summer_time(t):
    """Gilt zur Normalzeit t (Winterzeit, z. B. MEZ) die Sommerzeit?
    EU-Regel: letzter Sonntag im März 02:00 bis letzter Sonntag im
    Oktober 02:00 Normalzeit (= 03:00 Sommerzeit)."""
    y = t[0]
    s = to_seconds(t)
    start = to_seconds((y, 3, last_sunday(y, 3), 2, 0, 0))
    end = to_seconds((y, 10, last_sunday(y, 10), 2, 0, 0))
    return start <= s < end


def standard_to_local(t):
    """Normalzeit -> Uhrzeit, wie sie an der Wand hängt (Sommerzeit +1 h)."""
    return add_seconds(t, 3600) if is_summer_time(t) else tuple(t[:6])


def local_to_standard(t):
    """Wanduhr-Zeit -> Normalzeit."""
    s = add_seconds(t, -3600)
    return s if is_summer_time(s) else tuple(t[:6])
