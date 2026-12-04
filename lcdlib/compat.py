# lcdlib/compat.py
# Kompatibilität mit anderen bekannten LCD-Bibliotheken.
#
# Vorhandener Code kann (fast) unverändert weiterlaufen – mit allen
# Vorteilen von lcdlib (flackerfrei, Umlaute, Menüs, Fehlermeldungen):
#
#   python_lcd (MicroPython, dhylands)         -> I2cLcd
#       from lcdlib.compat import I2cLcd
#       lcd = I2cLcd(i2c, 0x27, 4, 20)
#       lcd.putstr("Hallo\nWelt")
#
#   LiquidCrystal_I2C (Arduino)                 -> LiquidCrystal_I2C
#       from lcdlib.compat import LiquidCrystal_I2C
#       lcd = LiquidCrystal_I2C(0x27, 20, 4)
#       lcd.init(); lcd.backlight(); lcd.setCursor(0, 0); lcd.print("Hallo")
#
#   Adafruit CircuitPython CharLCD              -> Character_LCD_I2C
#       from lcdlib.compat import Character_LCD_I2C
#       lcd = Character_LCD_I2C(i2c, 20, 4)
#       lcd.message = "Hallo\nWelt"
#
#   RPLCD (Raspberry Pi)                        -> CharLCD
#       from lcdlib.compat import CharLCD
#       lcd = CharLCD("PCF8574", 0x27, cols=20, rows=4)
#       lcd.cursor_pos = (1, 0)          # (Zeile, Spalte)!
#       lcd.write_string("Hallo")
#
# Alle Klassen nutzen das gemeinsame lcdlib-LCD. Danach funktionieren auch
# alle lcdlib-Befehle (Menüs, Tastaturen ...), z. B. lcdlib.Menu(...).

from . import state
from .core.lcd import LCD
from .menus.screen import Navigator


def _start(i2c=None, **settings):
    lcd = LCD(i2c, **settings)
    lcd.nav = Navigator(lcd, state.buttons)
    state.lcd = lcd
    state.nav = lcd.nav
    state.lcds[:] = [lcd]
    return lcd


# =================================================================== python_lcd
class I2cLcd:
    """Gleiche Befehle wie I2cLcd/LcdApi aus python_lcd (MicroPython).

    Unterschied in der Reihenfolge beachten: I2cLcd(i2c, adresse, ZEILEN, SPALTEN)."""

    def __init__(self, i2c, i2c_addr, num_lines, num_columns):
        self.lcd = _start(i2c, address=i2c_addr, cols=num_columns, rows=num_lines,
                          overflow="cut")
        self.num_lines = num_lines
        self.num_columns = num_columns
        self.cursor_x = 0
        self.cursor_y = 0
        self.implied_newline = False

    def clear(self):
        self.lcd.clear()
        self.cursor_x = 0
        self.cursor_y = 0

    def show_cursor(self):
        self.lcd.cursor_on()

    def hide_cursor(self):
        self.lcd.cursor_off()

    def blink_cursor_on(self):
        self.lcd.cursor_on()
        self.lcd.cursor_blink(True)

    def blink_cursor_off(self):
        self.lcd.cursor_blink(False)

    def display_on(self):
        self.lcd.display_on()

    def display_off(self):
        self.lcd.display_off()

    def backlight_on(self):
        self.lcd.backlight_on()

    def backlight_off(self):
        self.lcd.backlight_off()

    def move_to(self, cursor_x, cursor_y):
        self.cursor_x = cursor_x
        self.cursor_y = cursor_y
        self.lcd.set_cursor(cursor_x, cursor_y)

    def putchar(self, char):
        """Ein Zeichen schreiben. '\\n' = neue Zeile; am Zeilenende wird
        automatisch in die nächste Zeile umgebrochen (wie python_lcd)."""
        if char == "\n":
            if self.implied_newline:
                self.implied_newline = False
                return
            self.cursor_x = self.num_columns
        else:
            self.lcd.renderer.put(self.cursor_x, self.cursor_y, self.lcd.charset.cell(char))
            self.cursor_x += 1
        if self.cursor_x >= self.num_columns:
            self.cursor_x = 0
            self.cursor_y += 1
            self.implied_newline = (char != "\n")
        if self.cursor_y >= self.num_lines:
            self.cursor_y = 0
        self.lcd.x = self.cursor_x
        self.lcd.y = self.cursor_y
        self.lcd._flush()

    def putstr(self, string):
        self.lcd.hold()
        for ch in string:
            self.putchar(ch)
        self.lcd.release()

    def custom_char(self, location, charmap):
        self.lcd.create_char(location & 7, list(charmap)[:8])
        self.move_to(self.cursor_x, self.cursor_y)

    # Low-Level-Namen aus python_lcd
    def hal_write_command(self, cmd):
        self.lcd.command(cmd)

    def hal_write_data(self, data):
        self.lcd.write(bytes((data,)))

    def hal_backlight_on(self):
        self.backlight_on()

    def hal_backlight_off(self):
        self.backlight_off()

    def hal_sleep_us(self, usecs):
        from .utils import timing
        timing.sleep_ms(max(1, usecs // 1000))


# ============================================================ LiquidCrystal_I2C
class LiquidCrystal_I2C:
    """Arduino-Namen (LiquidCrystal_I2C) für MicroPython.
    LiquidCrystal_I2C(adresse, spalten, zeilen, sda=21, scl=22)"""

    def __init__(self, addr=0x27, cols=16, rows=2, sda=21, scl=22, i2c=None, **settings):
        self._args = dict(settings, address=addr, cols=cols, rows=rows, sda=sda, scl=scl)
        self._i2c = i2c
        self.lcd = None

    def _l(self):
        if self.lcd is None:
            self.init()
        return self.lcd

    def init(self):
        self.lcd = _start(self._i2c, **self._args)

    def begin(self, cols=None, rows=None):
        if cols:
            self._args["cols"] = cols
        if rows:
            self._args["rows"] = rows
        self.init()

    def clear(self):
        self._l().clear()

    def home(self):
        self._l().home()

    def setCursor(self, col, row):
        self._l().set_cursor(col, row)

    def print(self, value, base=None):
        if base == 16 and isinstance(value, int):
            value = "{:X}".format(value)
        elif base == 2 and isinstance(value, int):
            value = "{:b}".format(value)
        return self._l().print(value)

    def write(self, value):
        lcd = self._l()
        if isinstance(value, int):
            return lcd.write_char(value)
        return lcd.print(value)

    def printstr(self, text):
        return self._l().print(text)

    def display(self):
        self._l().display_on()

    def noDisplay(self):
        self._l().display_off()

    def cursor(self):
        self._l().cursor_on()

    def noCursor(self):
        self._l().cursor_off()

    def blink(self):
        self._l().cursor_blink(True)

    def noBlink(self):
        self._l().cursor_blink(False)

    def backlight(self):
        self._l().backlight_on()

    def noBacklight(self):
        self._l().backlight_off()

    def setBacklight(self, value):
        self._l().backlight(bool(value))

    def scrollDisplayLeft(self):
        self._l().scroll_left()

    def scrollDisplayRight(self):
        self._l().scroll_right()

    def leftToRight(self):
        self._l().left_to_right()

    def rightToLeft(self):
        self._l().right_to_left()

    def autoscroll(self):
        self._l().autoscroll(True)

    def noAutoscroll(self):
        self._l().autoscroll(False)

    def createChar(self, location, charmap):
        self._l().create_char(location & 7, list(charmap)[:8])

    def load_custom_character(self, char_num, rows):
        self.createChar(char_num, rows)

    def command(self, value):
        self._l().command(value)

    # Aliasse aus der Bibliothek
    cursor_on = cursor
    cursor_off = noCursor
    blink_on = blink
    blink_off = noBlink


# ======================================================================= RPLCD
class CharLCD:
    """Befehle wie RPLCD.i2c.CharLCD (Raspberry Pi), für den ESP32.
    Achtung: cursor_pos ist bei RPLCD (ZEILE, SPALTE)."""

    def __init__(self, i2c_expander="PCF8574", address=0x27, port=None, cols=20, rows=4,
                 dotsize=8, charmap="A00", auto_linebreaks=True, backlight_enabled=True,
                 sda=21, scl=22, i2c=None):
        self.lcd = _start(i2c, address=address, cols=cols, rows=rows, sda=sda, scl=scl,
                          rom=charmap if charmap in ("A00", "A02") else "A00",
                          backlight=backlight_enabled,
                          overflow="wrap" if auto_linebreaks else "cut")
        self.auto_linebreaks = auto_linebreaks
        self._cursor_mode = "hide"

    @property
    def cursor_pos(self):
        x, y = self.lcd.get_cursor()
        return (y, x)

    @cursor_pos.setter
    def cursor_pos(self, value):
        row, col = value
        self.lcd.set_cursor(col, row)

    def write_string(self, value):
        lcd = self.lcd
        parts = str(value).replace("\r\n", "\n").split("\n")
        for i, p in enumerate(parts):
            if i:
                self.crlf()
            lcd.print(p)

    def clear(self):
        self.lcd.clear()

    def home(self):
        self.lcd.home()

    def close(self, clear=False):
        if clear:
            self.lcd.clear()

    def shift_display(self, amount):
        if amount < 0:
            self.lcd.scroll_left(-amount)
        elif amount > 0:
            self.lcd.scroll_right(amount)

    def create_char(self, location, bitmap):
        self.lcd.create_char(location & 7, list(bitmap)[:8])

    def cr(self):
        self.lcd.set_cursor(0, self.lcd.y)

    def lf(self):
        y = self.lcd.y + 1
        if y >= self.lcd.rows:
            y = 0
        self.lcd.set_cursor(min(self.lcd.x, self.lcd.cols - 1), y)

    def crlf(self):
        y = self.lcd.y + 1
        if y >= self.lcd.rows:
            y = 0
        self.lcd.set_cursor(0, y)

    @property
    def cursor_mode(self):
        return self._cursor_mode

    @cursor_mode.setter
    def cursor_mode(self, mode):
        self._cursor_mode = mode
        if mode == "hide":
            self.lcd.cursor_off()
        elif mode == "line":
            self.lcd.cursor_blink(False)
            self.lcd.cursor_on()
        elif mode == "blink":
            self.lcd.renderer.cursor_visible = False
            self.lcd.cursor_blink(True)

    @property
    def display_enabled(self):
        return self.lcd.renderer.display_on

    @display_enabled.setter
    def display_enabled(self, on):
        if on:
            self.lcd.display_on()
        else:
            self.lcd.display_off()

    @property
    def backlight_enabled(self):
        return self.lcd.backlight()

    @backlight_enabled.setter
    def backlight_enabled(self, on):
        self.lcd.backlight(bool(on))


# ================================================ Adafruit CircuitPython CharLCD
LEFT_TO_RIGHT = 0
RIGHT_TO_LEFT = 1


class Character_LCD_I2C:
    """Befehle wie adafruit_character_lcd.character_lcd_i2c (CircuitPython).
    Character_LCD_I2C(i2c, spalten, zeilen, address=0x27)"""

    LEFT_TO_RIGHT = LEFT_TO_RIGHT
    RIGHT_TO_LEFT = RIGHT_TO_LEFT

    def __init__(self, i2c, columns, lines, address=None, backlight_inverted=False):
        self.lcd = _start(i2c, address=address if address is not None else 0x27,
                          cols=columns, rows=lines, backlight_active_low=backlight_inverted)
        self.columns = columns
        self.lines = lines
        self.column_align = False
        self._message = None
        self._direction = LEFT_TO_RIGHT
        self._col = 0
        self._row = 0

    def clear(self):
        self.lcd.clear()
        self._col = self._row = 0

    def home(self):
        self.lcd.home()
        self._col = self._row = 0

    def cursor_position(self, column, row):
        column = min(max(column, 0), self.columns - 1)
        row = min(max(row, 0), self.lines - 1)
        self._col, self._row = column, row
        self.lcd.set_cursor(column, row)

    @property
    def message(self):
        return self._message

    @message.setter
    def message(self, text):
        """Text ab cursor_position schreiben; '\n' = nächste Zeile
        (bei column_align=True in derselben Startspalte, sonst Spalte 0)."""
        self._message = text
        lcd = self.lcd
        start = self._col
        row = self._row
        lcd.hold()
        try:
            for i, line in enumerate(str(text).split("\n")):
                if i:
                    row += 1
                    if row >= self.lines:
                        break
                col = start if (i == 0 or self.column_align) else 0
                if self._direction == RIGHT_TO_LEFT:
                    if i and not self.column_align:
                        col = self.columns - 1
                    for ch in line:
                        if 0 <= col < self.columns:
                            lcd.renderer.put(col, row, lcd.charset.cell(ch))
                        col -= 1
                else:
                    lcd.renderer.text(col, row, line[:max(0, self.columns - col)])
        finally:
            lcd.release()

    @property
    def cursor(self):
        return self.lcd.renderer.cursor_visible

    @cursor.setter
    def cursor(self, on):
        if on:
            self.lcd.cursor_on()
        else:
            self.lcd.cursor_off()

    @property
    def blink(self):
        return self.lcd.renderer.cursor_blink

    @blink.setter
    def blink(self, on):
        self.lcd.cursor_blink(bool(on))

    @property
    def display(self):
        return self.lcd.renderer.display_on

    @display.setter
    def display(self, on):
        if on:
            self.lcd.display_on()
        else:
            self.lcd.display_off()

    @property
    def backlight(self):
        return self.lcd.backlight()

    @backlight.setter
    def backlight(self, on):
        self.lcd.backlight(bool(on))

    @property
    def text_direction(self):
        return self._direction

    @text_direction.setter
    def text_direction(self, direction):
        if direction not in (LEFT_TO_RIGHT, RIGHT_TO_LEFT):
            from .core.errors import LCDError
            raise LCDError("text_direction muss LEFT_TO_RIGHT oder RIGHT_TO_LEFT sein.")
        self._direction = direction

    def move_left(self):
        self.lcd.scroll_left()

    def move_right(self):
        self.lcd.scroll_right()

    def create_char(self, location, pattern):
        self.lcd.create_char(location & 7, list(pattern)[:8])
