# lcdlib/menus/keyboard.py
# Virtuelle Tastaturen auf dem Zeichen-LCD.
#
# Buchstabentastatur (Keyboard) und Zahlentastatur (NumberKeyboard) sind
# zwei EIGENE Module mit eigenem Raster. Beide nutzen dieselben 5 Tasten.
#
# 20x4-Buchstabentastatur:
#   NAME:MAX         3/10      <- Eingabefeld
#   ABCDEFGHIJKLMNOPQRST
#   UVWXYZÄÖÜß- ␣ ⌫          ␣ = Leerzeichen, ⌫ = Löschen (2 Zellen)
#   <--              -->      <-- vorheriger Schritt, --> nächster Schritt
#
# Markierung: Die ausgewählte Taste wird INVERTIERT dargestellt (helle
# Pixel auf dunklem Grund wird zu hellem Hintergrund). Dazu erzeugt die
# Bibliothek eigene Zeichen. Pfeile und Löschen werden komplett markiert.
#
# Ergebnis bei Abschluss:  ("next", wert) bei -->,  ("prev", wert) bei <--
# Mit back=False fehlt <-- (z. B. wenn es keinen Bildschirm davor gibt).
#
# ←/→ am Rand springen in DERSELBEN Zeile auf die andere Seite.

from .screen import Screen
from ..input.cursor import (GridCursor, parse_layout, CHAR, SPACE, DELETE,
                            PREV, NEXT, SIGN, DOT)
from ..utils.text import truncate, pad_left
from ..utils import timing
from .. import state
from ..core.errors import LCDError

LETTERS_20 = [
    "ABCDEFGHIJKLMNOPQRST",
    "UVWXYZÄÖÜß- {SP} {DEL}",
    "{<}              {>}",
]
LETTERS_16 = [
    "ABCDEFGHIJKLMNOP",
    "QRSTUVWXYZÄÖÜß-{SP}",
    "{<}  {DEL}      {>}",
]
LETTERS_8 = [            # für 8-spaltige LCDs (z. B. 8x2)
    "ABCDEFGH",
    "IJKLMNOP",
    "QRSTUVWX",
    "YZÄÖÜß-{SP}",
    "{<}{DEL}{>}",
]
NUMBERS_20 = [
    "0 1 2 3 4 5 6 7 8 9",
    "{-} {.}               {DEL}",
    "{<}              {>}",
]
NUMBERS_16 = [
    "0123456789  {-}{.}{DEL}",
    "{<}          {>}",
]
NUMBERS_8 = [
    "01234567",
    "89 {-}{.}{DEL}",
    "{<}  {>}",
]


def _pick(cols, l20, l16, l8):
    if cols >= 20:
        return l20
    if cols >= 16:
        return l16
    return l8


class _GridInput(Screen):
    """Gemeinsame Logik beider Tastaturen."""

    def __init__(self, title, value, max_length, cursor, wrap, back=True):
        Screen.__init__(self)
        self.back = back                # False: keine <-- Taste
        self.title = title
        self.value = value
        self.max_length = max_length
        self.cursor_style = cursor      # "invert", "blink", "underline"
        self.wrap = wrap
        self.mask = None                # z. B. "*" für Passwörter
        self.layout_rows = None         # eigenes Layout
        self.top = 0
        self.message = None
        self.message_start = 0
        self.message_ms = 0
        self.grid = None
        self.cursor = None
        self._start_select = None
        self.on_change = None           # Funktion(wert) bei jeder Änderung

    # ---------------------------------------------------- Layout
    def default_layout(self, cols):
        raise NotImplementedError

    def removed_keys(self):
        return ()

    def _removed(self):
        out = tuple(self.removed_keys())
        if not self.back:
            out += (PREV,)
        return out

    def set_back(self, on=True):
        """<-- Taste ein-/ausblenden."""
        self.back = on
        self.grid = None

    def build(self):
        lcd = state.require_lcd()
        if lcd.rows < 2:
            raise LCDError("Tastaturen brauchen ein LCD mit mindestens 2 Zeilen.")
        rows = self.layout_rows or self.default_layout(lcd.cols)
        try:
            self.grid = parse_layout(rows, self._removed())
        except ValueError as e:
            raise LCDError("Tastatur-Layout fehlerhaft: {}".format(e))
        for line in self.grid:
            for k in line:
                if k.x + k.w > lcd.cols:
                    raise LCDError("Tastatur-Layout ist breiter als das LCD ({} Spalten).\n"
                                   "Zeile: {}".format(lcd.cols, "".join(
                                       "".join(c if len(c) == 1 else "#" for c in kk.cells)
                                       for kk in line)))
        if not any(self.grid):
            raise LCDError("Tastatur-Layout enthält keine Tasten.")
        self.cursor = GridCursor(self.grid, self.wrap)
        if self._start_select is not None:
            v = self._start_select
            if isinstance(v, tuple):
                self.cursor.row, self.cursor.col = v
            elif v in (SPACE, DELETE, PREV, NEXT, SIGN, DOT):
                self.cursor.select(None, v)
            else:
                self.cursor.select(v)

    def set_layout(self, rows):
        """Eigenes Raster festlegen (Liste von Textzeilen, siehe Doku).
        None = Standardlayout."""
        self.layout_rows = rows
        self.grid = None

    def set_cursor(self, key):
        """Startauswahl: Zeichen (z. B. "A"), "delete", "space", "prev",
        "next" oder (zeile, spalte)."""
        self._start_select = key
        if self.cursor:
            self.build()

    def set_value(self, value):
        self.value = "" if value is None else str(value)
        self.refresh()

    def get_value(self):
        return self.value

    def set_max_length(self, n):
        self.max_length = n

    def flash(self, text, ms=1200):
        """Kurze Meldung im Eingabefeld anzeigen."""
        self.message = text
        self.message_start = timing.ticks_ms()
        self.message_ms = ms
        self.refresh()

    # ---------------------------------------------------- Anzeige
    def on_open(self):
        if self.grid is None:
            self.build()

    def shown_value(self):
        v = self.value
        if self.mask:
            v = self.mask * len(v)
        return v

    def draw_input_line(self, lcd):
        r = lcd.renderer
        cols = lcd.cols
        if self.message:
            r.text(0, 0, truncate(self.message, cols))
            return
        label = (self.title + ":") if self.title else ""
        counter = ""
        if self.max_length and cols >= 20:
            counter = " {}/{}".format(len(self.value), self.max_length)
        room = cols - len(label) - len(counter)
        if room < 4:
            label = truncate(label, max(0, cols - len(counter) - 4))
            room = cols - len(label) - len(counter)
        v = self.shown_value()
        show = v + "_" if (not self.max_length or len(self.value) < self.max_length) else v
        if len(show) > room:
            show = show[len(show) - room:]
        r.text(0, 0, label + show)
        if counter:
            r.text(cols - len(counter), 0, counter)

    def draw(self, lcd):
        if self.grid is None:
            self.build()
        r = lcd.renderer
        self.draw_input_line(lcd)
        area = lcd.rows - 1
        # sichtbaren Bereich so verschieben, dass die Auswahl sichtbar ist
        rows = len(self.grid)
        if self.cursor.row < self.top:
            self.top = self.cursor.row
        elif self.cursor.row >= self.top + area:
            self.top = self.cursor.row - area + 1
        self.top = max(0, min(self.top, max(0, rows - area)))
        sel = self.cursor.current()
        for line in range(area):
            gi = self.top + line
            if gi >= rows:
                break
            y = 1 + line
            for k in self.grid[gi]:
                selected = (k is sel)
                for i in range(k.w):
                    ident = k.cells[i]
                    x = k.x + i
                    if x >= lcd.cols:
                        break
                    if selected and self.cursor_style == "invert":
                        r.put(x, y, "inv:" + ident)
                    elif len(ident) == 1:
                        r.put(x, y, lcd.charset.cell(ident))
                    else:
                        r.put(x, y, ident)
                if selected and self.cursor_style in ("blink", "underline"):
                    r.cursor_x, r.cursor_y = k.x, y
                    if self.cursor_style == "blink":
                        r.cursor_blink = True
                    else:
                        r.cursor_visible = True

    def tick(self, now):
        if self.message and timing.ticks_diff(now, self.message_start) >= self.message_ms:
            self.message = None
            return True
        return False

    # ---------------------------------------------------- Bedienung
    def handle(self, name, kind):
        if self.grid is None:
            self.build()
        if name in ("up", "down", "left", "right"):
            if self.message:
                self.message = None
            return self.cursor.move(name)
        if name == "ok" and kind == "press":
            k = self.cursor.current()
            if k is None:
                return False
            self.message = None
            self.activate(k)
            return True
        return False

    def changed(self):
        if self.on_change:
            self.on_change(self.value)

    def activate(self, key):
        if key.kind == DELETE:
            if self.value:
                self.value = self.value[:-1]
                self.changed()
        elif key.kind == PREV:
            self.close(("prev", self.result_value()))
        elif key.kind == NEXT:
            err = self.validate()
            if err:
                self.flash(err)
            else:
                self.close(("next", self.result_value()))
        else:
            self.add_char(key)

    def can_add(self):
        if self.max_length and len(self.value) >= self.max_length:
            self.flash("MAX {} ZEICHEN".format(self.max_length))
            return False
        return True

    def validate(self):
        return None

    def result_value(self):
        return self.value

    def run(self):
        """Tastatur anzeigen. Gibt ("next", wert) oder ("prev", wert) zurück."""
        nav = state.require_nav()
        return nav.run(self)


class Keyboard(_GridInput):
    """Buchstabentastatur: A-Z, Ä Ö Ü ß, -, Leerzeichen, Löschen, <-- -->."""

    def __init__(self, title="TEXT", value="", max_length=None, min_length=0,
                 allow_empty=True, space=True, delete=True, password=False,
                 cursor="invert", wrap=True, layout=None, back=True):
        _GridInput.__init__(self, title, "" if value is None else str(value),
                            max_length, cursor, wrap, back)
        self.min_length = min_length
        self.allow_empty = allow_empty
        self.space = space
        self.delete = delete
        self.layout_rows = layout
        if password:
            self.mask = "*"

    def default_layout(self, cols):
        return _pick(cols, LETTERS_20, LETTERS_16, LETTERS_8)

    def removed_keys(self):
        out = []
        if not self.space:
            out.append(SPACE)
        if not self.delete:
            out.append(DELETE)
        return tuple(out)

    def set_delete(self, on=True):
        self.delete = on
        self.grid = None

    def set_space(self, on=True):
        self.space = on
        self.grid = None

    def add_char(self, key):
        if not self.can_add():
            return
        if key.kind == SPACE:
            self.value += " "
        elif key.kind == CHAR:
            self.value += key.value
        self.changed()

    def validate(self):
        n = len(self.value.strip())
        if n == 0 and not self.allow_empty:
            return "EINGABE FEHLT"
        if n and n < self.min_length:
            return "MIN {} ZEICHEN".format(self.min_length)
        if not n and self.min_length:
            return "MIN {} ZEICHEN".format(self.min_length)
        return None

    def result_value(self):
        return self.value.strip()


class NumberKeyboard(_GridInput):
    """Zahlentastatur mit eigenem Raster: 0-9, Löschen, optional - und ."""

    def __init__(self, title="ZAHL", value=None, min_value=None, max_value=None,
                 max_length=None, decimal=False, allow_empty=False, as_string=False,
                 password=False, cursor="invert", wrap=True, layout=None, delete=True,
                 min_length=0, back=True):
        _GridInput.__init__(self, title, "" if value is None else str(value),
                            max_length, cursor, wrap, back)
        self.min_value = min_value
        self.max_value = max_value
        self.decimal = decimal
        self.allow_empty = allow_empty
        self.as_string = as_string      # z. B. PIN mit führenden Nullen
        self.min_length = min_length    # Mindestanzahl Ziffern
        self.delete = delete
        self.layout_rows = layout
        if password:
            self.mask = "*"

    def default_layout(self, cols):
        return _pick(cols, NUMBERS_20, NUMBERS_16, NUMBERS_8)

    def removed_keys(self):
        out = []
        if not (self.min_value is not None and self.min_value < 0) or self.as_string:
            out.append(SIGN)
        if not self.decimal or self.as_string:
            out.append(DOT)
        if not self.delete:
            out.append(DELETE)
        return tuple(out)

    def set_min(self, v):
        self.min_value = v
        self.grid = None

    def set_max(self, v):
        self.max_value = v

    def set_delete(self, on=True):
        self.delete = on
        self.grid = None

    def digits(self):
        return len([c for c in self.value if "0" <= c <= "9"])

    def add_char(self, key):
        v = self.value
        if key.kind == SIGN:
            self.value = v[1:] if v.startswith("-") else "-" + v
            self.changed()
            return
        if key.kind == DOT:
            if "." in v:
                return
            self.value = (v if v not in ("", "-") else v + "0") + "."
            self.changed()
            return
        if self.max_length and self.digits() >= self.max_length:
            self.flash("MAX {} ZIFFERN".format(self.max_length))
            return
        self.value = v + key.value
        self.changed()

    def number(self):
        """Aktuellen Wert als Zahl (oder None)."""
        v = self.value
        if v in ("", "-", ".", "-."):
            return None
        try:
            if self.decimal:
                return float(v)
            return int(v)
        except ValueError:
            return None

    def validate(self):
        if self.value in ("", "-"):
            return None if self.allow_empty else "EINGABE FEHLT"
        if self.min_length and self.digits() < self.min_length:
            return "MIN {} ZIFFERN".format(self.min_length)
        if self.as_string:
            return None
        n = self.number()
        if n is None:
            return "UNGÜLTIG"
        if self.min_value is not None and n < self.min_value:
            return "MIN {}".format(self.min_value)
        if self.max_value is not None and n > self.max_value:
            return "MAX {}".format(self.max_value)
        return None

    def result_value(self):
        if self.as_string:
            return self.value
        return self.number()

    def get_value(self):
        return self.result_value()

    def draw_input_line(self, lcd):
        _GridInput.draw_input_line(self, lcd)
        # Wertebereich rechts anzeigen, falls Platz (nur ohne Zähler/Meldung)
        if self.message or self.max_length or lcd.cols < 20:
            return
        if self.min_value is not None and self.max_value is not None and not self.as_string:
            hint = "{}..{}".format(self.min_value, self.max_value)
            used = len(self.title) + 2 + len(self.shown_value()) + 1
            if used + len(hint) < lcd.cols:
                lcd.renderer.text(lcd.cols - len(hint), 0, pad_left(hint, len(hint)))
