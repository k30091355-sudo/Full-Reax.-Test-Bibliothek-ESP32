# lcdlib/rtc/ui.py
# Uhr mit den fünf Tasten stellen:
#
#   ┌────────────────────┐
#   │UHR STELLEN         │
#   │MI 03.12.2026 14:30 │   ↑ ↓  Wert ändern (Halten = schnell)
#   │   ^^               │   → / OK  nächstes Feld,  ←  voriges Feld
#   │OK=WEITER  <=Zurück │   OK beim letzten Feld = speichern
#   └────────────────────┘   ← beim ersten Feld = abbrechen

from ..menus.screen import Screen
from ..utils.text import truncate
from . import calendar as cal

# Feld: (Name, Position im Text ohne Wochentag, Breite)
_FIELDS = (("TAG", 0, 2), ("MONAT", 3, 2), ("JAHR", 6, 4), ("STUNDE", 11, 2), ("MINUTE", 14, 2))


class SetClockScreen(Screen):
    repeat_keys = ("up", "down")

    def __init__(self, t, title="UHR STELLEN"):
        Screen.__init__(self)
        self.title = title
        self.v = [t[2], t[1], t[0], t[3], t[4]]      # Tag, Monat, Jahr, Std, Min
        self.field = 0

    def time(self):
        d, m, y, h, mi = self.v
        return (y, m, d, h, mi, 0)

    def text(self):
        d, m, y, h, mi = self.v
        return "{:02d}.{:02d}.{:04d} {:02d}:{:02d}".format(d, m, y, h, mi)

    def draw(self, lcd):
        r = lcd.renderer
        cols = lcd.cols
        big = lcd.rows >= 4
        row = 1 if big else 0
        off = 3 if cols >= 19 else 0
        if big:
            r.text(0, 0, truncate(self.title, cols))
        line = self.text()
        if off:
            d, m, y = self.v[0], self.v[1], self.v[2]
            line = cal.WEEKDAYS[cal.weekday(y, m, d)] + " " + line
        r.text(0, row, truncate(line, cols))
        _, x, w = _FIELDS[self.field]
        r.text(0, row + 1, truncate(" " * (off + x) + "^" * w, cols))
        if big:
            last = self.field == len(_FIELDS) - 1
            r.text(0, 3, truncate(("OK=SPEICHERN" if last else "OK=WEITER") + "  <=Zurück", cols))

    def _fix_day(self):
        n = cal.days_in_month(self.v[2], self.v[1])
        if self.v[0] > n:
            self.v[0] = n

    def handle(self, name, kind):
        if name in ("up", "down"):
            step = 1 if name == "up" else -1
            f = self.field
            lo, hi = ((1, cal.days_in_month(self.v[2], self.v[1])), (1, 12), (2000, 2099),
                      (0, 23), (0, 59))[f]
            v = self.v[f] + step
            if v > hi:
                v = lo
            elif v < lo:
                v = hi
            self.v[f] = v
            self._fix_day()
            return True
        if kind != "press":
            return False
        if name in ("right", "ok"):
            if self.field < len(_FIELDS) - 1:
                self.field += 1
            elif name == "ok":
                self.close(self.time())
            return True
        if name == "left":
            if self.field == 0:
                self.close(None)
            else:
                self.field -= 1
            return True
        return False
