# lcdlib/core/lcd.py
# Die "normale" LCD-Bibliothek (ähnlich LiquidCrystal_I2C):
# Text, Zahlen, Cursor, Display, Beleuchtung, eigene Zeichen, Befehle.
#
# Alles wird über den Renderer geschrieben -> kein Flackern und nur
# geänderte Zeichen werden übertragen. Mit auto_flush=True (Standard)
# erscheint jede Ausgabe sofort.

from . import glyphs
from .charset import Charset
from .config import Config
from .driver import HD44780
from .errors import LCDError, report, set_error_mode
from .i2c import create_i2c, scan, find_lcd, hexaddr
from .renderer import Renderer
from ..utils.text import format_number, wrap, align as _align


class LCD:
    missing = False     # True: kein LCD angeschlossen (init(required=False))

    def __init__(self, i2c=None, **settings):
        self.config = Config(**settings)
        c = self.config
        set_error_mode(c.errors)
        self.i2c = i2c or create_i2c(c.sda, c.scl, c.i2c_freq, c.i2c_bus)
        address = c.address
        if address is None or c.check_address:
            found = scan(self.i2c)
            if address is None:
                address = find_lcd(self.i2c)
                if address is None:
                    raise LCDError("Kein LCD gefunden. Gefundene Geräte: {}\nVerkabelung (SDA/SCL/VCC/GND) prüfen.".format(
                        ", ".join(hexaddr(a) for a in found) or "keine"))
            elif found and address not in found:
                raise LCDError("Adresse {} nicht gefunden.\nGefunden: {}\n"
                               "Tipp: lcdlib.scan_i2c()".format(
                                   hexaddr(address), ", ".join(hexaddr(a) for a in found)))
            elif not found:
                raise LCDError("Adresse {} nicht gefunden.\nKeine I2C-Geräte am Bus "
                               "(SDA={}, SCL={}). Verkabelung prüfen.".format(
                                   hexaddr(address), c.sda, c.scl))
        self.address = address
        self.cols = c.cols
        self.rows = c.rows
        self.charset = Charset(c.charset, c.rom)
        self.driver = HD44780(self.i2c, address, self.cols, self.rows, c.backlight,
                              c.pin_map, c.backlight_active_low, c.i2c_retries)
        self.renderer = Renderer(self.driver, self.cols, self.rows, self.charset)
        self.auto_flush = True
        self._hold = 0
        self.x = 0          # Textcursor (für print())
        self.y = 0
        self._backlight = c.backlight
        self._raw_mode = False
        self.renderer.cursor_visible = c.cursor
        self.renderer.cursor_blink = c.blink
        if c.autoscroll:
            self.autoscroll(True)
        self.renderer.invalidate()
        self.renderer.apply_cursor()

    # ------------------------------------------------------- intern
    def _flush(self):
        if self.auto_flush and self._hold == 0:
            self.renderer.cursor_x = self.x
            self.renderer.cursor_y = self.y
            self.renderer.flush()

    def hold(self):
        """Ausgaben sammeln (nicht sofort senden). Mit release() senden."""
        self._hold += 1

    def release(self):
        if self._hold > 0:
            self._hold -= 1
        self._flush()

    def flush(self):
        """Puffer sofort übertragen."""
        self.renderer.cursor_x = self.x
        self.renderer.cursor_y = self.y
        self.renderer.flush()

    def _check_pos(self, x, y):
        if not (isinstance(x, int) and isinstance(y, int)):
            return report("Position muss aus ganzen Zahlen bestehen (x={}, y={}).\n"
                          "Beispiel: lcdlib.print_at(0, 1, \"Text\")".format(x, y))
        if x < 0 or x >= self.cols:
            return report("Position X={} liegt außerhalb des Displays (0..{}).".format(x, self.cols - 1))
        if y < 0 or y >= self.rows:
            return report("Position Y={} liegt außerhalb des Displays (0..{}).".format(y, self.rows - 1))
        return True

    # ------------------------------------------------- Informationen
    def width(self):
        return self.cols

    def height(self):
        return self.rows

    def get_size(self):
        return (self.cols, self.rows)

    def get_address(self):
        return self.address

    def get_cursor(self):
        return (self.x, self.y)

    # ---------------------------------------------------------- Text
    def clear(self):
        """Display löschen, Cursor auf (0, 0)."""
        self.renderer.clear()
        self.x = 0
        self.y = 0
        self._flush()

    def home(self):
        """Cursor auf (0, 0), Inhalt bleibt."""
        self.x = 0
        self.y = 0
        if self._raw_mode:
            self.driver.home()
        self._flush()

    def set_cursor(self, x, y):
        """Cursor setzen: x = Spalte, y = Zeile (ab 0)."""
        if self._check_pos(x, y):
            self.x = x
            self.y = y
            self._flush()

    def print(self, *values, sep=" "):
        """Text an der aktuellen Cursorposition schreiben.
        Mehrere Werte werden wie bei print() mit Leerzeichen verbunden."""
        text = sep.join(v if isinstance(v, str) else str(v) for v in values)
        if self._raw_mode:
            return self._print_raw(text)
        mode = self.config.overflow
        if "\n" in text:
            parts = text.split("\n")
            ok = True
            for i, p in enumerate(parts):
                if i:
                    self.x = 0
                    self.y += 1
                    if self.y >= self.rows:
                        self.y = self.rows - 1
                        if mode == "error" and "".join(parts[i:]):
                            ok = report("Text hat mehr Zeilen, als das Display hat ({}).\n"
                                        "Weniger \\n benutzen oder auf mehrere Seiten verteilen.".format(
                                self.rows))
                        break
                ok = self._print_part(p, mode) and ok
            self._flush()
            return ok
        ok = self._print_part(text, mode)
        self._flush()
        return ok

    def _print_part(self, text, mode):
        free = self.cols - self.x
        if len(text) > free:
            if mode == "error":
                return report("Text '{}' ist zu lang ({} Zeichen, Platz: {}).\n"
                              "Kürzer schreiben oder lcdlib.print_wrap(...) benutzen.".format(
                    text, len(text), max(free, 0)))
            if mode == "wrap":
                while text:
                    free = self.cols - self.x
                    if free <= 0:
                        if self.y + 1 >= self.rows:
                            break
                        self.x = 0
                        self.y += 1
                        continue
                    part = text[:free]
                    self.renderer.text(self.x, self.y, part)
                    self.x += len(part)
                    text = text[free:]
                return True
        self.x += self.renderer.text(self.x, self.y, text)
        return True

    def print_at(self, x, y, *values, sep=" "):
        """Text ab Spalte x in Zeile y schreiben."""
        if not self._check_pos(x, y):
            return False
        self.x = x
        self.y = y
        return self.print(*values, sep=sep)

    def print_number(self, value, decimals=None, x=None, y=None, width=None, align="right"):
        """Zahl ausgeben (int oder float). decimals = Nachkommastellen."""
        if not isinstance(value, (int, float)):
            return report("print_number erwartet eine Zahl, nicht '{}'.\nText mit print_at(...) ausgeben.".format(value))
        text = format_number(value, decimals, width, align)
        if x is not None and y is not None:
            return self.print_at(x, y, text)
        return self.print(text)

    def print_line(self, y, text="", align="left"):
        """Ganze Zeile y schreiben (Rest wird gelöscht). align: left/right/center."""
        if not self._check_pos(0, y):
            return False
        self.renderer.text(0, y, _align(text, self.cols, align))
        self._flush()
        return True

    def print_center(self, y, text):
        return self.print_line(y, text, "center")

    def print_right(self, y, text):
        return self.print_line(y, text, "right")

    def print_wrap(self, text, y=0):
        """Text wortweise auf mehrere Zeilen verteilen (ab Zeile y)."""
        lines = wrap(text, self.cols)
        for line in lines:
            if y >= self.rows:
                break
            self.renderer.text(0, y, _align(line, self.cols))
            y += 1
        self._flush()
        return len(lines) <= self.rows

    def clear_line(self, y):
        if self._check_pos(0, y):
            self.renderer.clear_row(y)
            self._flush()

    def clear_area(self, x, y, width):
        if self._check_pos(x, y):
            self.renderer.clear_row(y, x, width)
            self._flush()

    # --------------------------------------------------- Cursor
    def cursor_on(self):
        self.renderer.cursor_visible = True
        self._flush()

    def cursor_off(self):
        self.renderer.cursor_visible = False
        self.renderer.cursor_blink = False
        self._flush()

    def cursor_blink(self, on=True):
        self.renderer.cursor_blink = bool(on)
        self._flush()

    # -------------------------------------------------- Display
    def display_on(self):
        self.renderer.display_on = True
        self.renderer.apply_cursor()

    def display_off(self):
        self.renderer.display_on = False
        self.renderer.apply_cursor()

    def backlight_on(self):
        self._backlight = True
        self.driver.backlight(True)

    def backlight_off(self):
        self._backlight = False
        self.driver.backlight(False)

    def backlight(self, on=None):
        """Ohne Argument: aktueller Zustand. Sonst ein-/ausschalten."""
        if on is None:
            return self._backlight
        if on:
            self.backlight_on()
        else:
            self.backlight_off()

    def scroll_left(self, steps=1):
        """Gesamten Displayinhalt nach links verschieben (Hardware)."""
        for _ in range(steps):
            self.driver.shift_display(False)

    def scroll_right(self, steps=1):
        for _ in range(steps):
            self.driver.shift_display(True)

    def autoscroll(self, on=True):
        """HD44780-Autoscroll: Beim Schreiben verschiebt sich das Display.
        In diesem Modus wird direkt (ohne Puffer) geschrieben."""
        self._raw_mode = bool(on)
        self.driver.entry_mode(True, bool(on))
        if on:
            self.driver.set_pos(self.x, self.y)
        else:
            self.redraw()

    def left_to_right(self):
        self._raw_mode = False
        self.driver.entry_mode(True, False)
        self.redraw()

    def right_to_left(self):
        """Schreibrichtung rechts nach links (direkter Modus)."""
        self._raw_mode = True
        self.driver.entry_mode(False, False)
        self.driver.set_pos(self.x, self.y)

    def _print_raw(self, text):
        data = bytearray()
        for ch in text:
            c = self.charset.cell(ch)
            if isinstance(c, str):
                c = glyphs.FALLBACK.get(c, 0x3F)
            data.append(c)
        self.driver.write_data(bytes(data))
        self.renderer.invalidate()
        return True

    def redraw(self):
        """Display komplett neu aus dem Puffer übertragen."""
        self.renderer.invalidate()
        self.flush()

    # ------------------------------------------------ eigene Zeichen
    def create_char(self, slot, glyph):
        """Eigenes Zeichen in Speicherplatz 0..7 ablegen.
        glyph: 8 Zahlen (Zeilen), jeweils 5 Bit, z. B.
            [0b00100, 0b01110, 0b11111, 0, 0, 0, 0, 0]
        Der Platz wird für dich reserviert und nicht mehr automatisch
        vergeben. Ausgabe mit write_char(slot)."""
        if not (isinstance(slot, int) and 0 <= slot <= 7):
            return report("Speicherplatz {} ungültig. Erlaubt sind 0..7.".format(slot))
        if len(glyph) != 8:
            return report("Ein eigenes Zeichen braucht genau 8 Zeilen (nicht {}).".format(len(glyph)))
        self.renderer.pin_slot(slot, bytes(b & 0x1F for b in glyph))
        self._flush()
        return True

    def free_char(self, slot):
        """Reservierten Speicherplatz wieder freigeben."""
        self.renderer.unpin_slot(slot)

    def define_glyph(self, name, glyph):
        """Benanntes eigenes Zeichen (wird automatisch einem Platz zugeordnet).
        Ausgabe mit write_glyph(name)."""
        glyphs.define(name, glyph)

    def write_char(self, code, x=None, y=None):
        """Zeichen mit LCD-Code ausgeben (0..7 = eigene Zeichen, sonst ROM)."""
        if x is not None and y is not None:
            if not self._check_pos(x, y):
                return False
            self.x, self.y = x, y
        if not (isinstance(code, int) and 0 <= code <= 255):
            return report("Zeichencode {} ungültig (0..255).".format(code))
        self.renderer.put(self.x, self.y, code)
        if self.x < self.cols - 1:
            self.x += 1
        self._flush()
        return True

    def write_glyph(self, name, x=None, y=None):
        """Benanntes Zeichen ausgeben, z. B. "heart", "bat3", "Ä"."""
        if glyphs.get(name) is None:
            return report("Unbekanntes Zeichen '{}'.\nlcdlib.glyph_names() zeigt alle eingebauten.".format(name))
        if x is not None and y is not None:
            if not self._check_pos(x, y):
                return False
            self.x, self.y = x, y
        self.renderer.put(self.x, self.y, name)
        if self.x < self.cols - 1:
            self.x += 1
        self._flush()
        return True

    def set_charset(self, mode="GERMAN", rom=None):
        self.charset.set_mode(mode, rom)

    def map_char(self, ch, target):
        self.charset.map_char(ch, target)

    # ------------------------------------------------- Low-Level
    def command(self, cmd):
        """Direktes HD44780-Kommando senden (für Fortgeschrittene).
        Achtung: Danach kennt der Puffer den Displayinhalt evtl. nicht mehr
        -> bei Bedarf redraw() aufrufen."""
        self.driver.command(cmd)
        self.renderer.invalidate()

    def write(self, data):
        """Direkte Datenübertragung (Zeichencodes) an der LCD-Adresse."""
        if isinstance(data, str):
            data = bytes(self.charset.cell(c) if isinstance(self.charset.cell(c), int)
                         else 0x3F for c in data)
        self.driver.write_data(data)
        self.renderer.invalidate()

    def reinit(self):
        """LCD-Controller neu initialisieren und Inhalt wiederherstellen."""
        self.driver.init()
        self.driver.backlight(self._backlight)
        self.renderer.restore_slots()
        self.flush()
