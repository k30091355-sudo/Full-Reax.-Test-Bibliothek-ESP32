# lcdlib/core/driver.py
# Low-Level-Treiber für HD44780-kompatible Zeichen-LCDs mit
# PCF8574-I²C-Adapter (der übliche "Rucksack" hinten am LCD).
#
# Belegung des PCF8574 (Standard bei fast allen Adaptern):
#   P0 = RS, P1 = RW, P2 = E (Enable), P3 = Hintergrundbeleuchtung,
#   P4..P7 = D4..D7 (das LCD läuft im 4-Bit-Modus)
#
# Dieser Treiber kennt KEINE Menüs. Er sendet nur Befehle und Daten.

from ..utils import timing
from .errors import LCDError

# --- HD44780-Befehle --------------------------------------------------------
CMD_CLEAR = 0x01
CMD_HOME = 0x02
CMD_ENTRY = 0x04        # + ENTRY_LEFT (0x02) + ENTRY_SHIFT (0x01)
CMD_DISPLAY = 0x08      # + DISPLAY_ON (0x04) + CURSOR_ON (0x02) + BLINK_ON (0x01)
CMD_SHIFT = 0x10        # + DISPLAY_MOVE (0x08) + MOVE_RIGHT (0x04)
CMD_FUNCTION = 0x20     # + 4BIT/2LINE (0x08)
CMD_CGRAM = 0x40
CMD_DDRAM = 0x80

ENTRY_LEFT = 0x02
ENTRY_SHIFT = 0x01
DISPLAY_ON = 0x04
CURSOR_ON = 0x02
BLINK_ON = 0x01

# --- PCF8574-Bits -----------------------------------------------------------
RS = 0x01
RW = 0x02
EN = 0x04
BL = 0x08


def row_offsets(cols, rows):
    """DDRAM-Startadressen der Zeilen (abhängig von der Displaygröße)."""
    if rows == 4 and cols == 16:
        return (0x00, 0x40, 0x10, 0x50)
    return (0x00, 0x40, 0x14, 0x54)


class HD44780:
    """Direkte Ansteuerung des LCD-Controllers."""

    def __init__(self, i2c, address, cols, rows, backlight=True):
        self.i2c = i2c
        self.address = address
        self.cols = cols
        self.rows = rows
        self.offsets = row_offsets(cols, rows)
        self._bl = BL if backlight else 0
        self._display = DISPLAY_ON
        self._entry = ENTRY_LEFT
        self.init()

    # ---------------------------------------------------------------- intern
    def _out(self, data):
        try:
            self.i2c.writeto(self.address, data)
        except OSError:
            raise LCDError(
                "Keine Antwort vom LCD an Adresse 0x{:02X}.\n"
                "Verkabelung (SDA/SCL/VCC/GND) prüfen.".format(self.address))

    def _nibble_bytes(self, out, i, value, rs):
        # High-Nibble, dann Low-Nibble; jeweils mit E=1 und dann E=0.
        hi = (value & 0xF0) | rs | self._bl
        lo = ((value << 4) & 0xF0) | rs | self._bl
        out[i] = hi | EN
        out[i + 1] = hi
        out[i + 2] = lo | EN
        out[i + 3] = lo

    def _send(self, data, rs):
        out = bytearray(len(data) * 4)
        i = 0
        for b in data:
            self._nibble_bytes(out, i, b, rs)
            i += 4
        self._out(out)

    def _write4(self, nibble):
        # Nur für die Initialisierung: ein einzelnes 4-Bit-Paket.
        v = (nibble & 0xF0) | self._bl
        self._out(bytes((v | EN, v)))

    # ------------------------------------------------------------ öffentlich
    def init(self):
        """LCD initialisieren (Datenblatt-Sequenz für 4-Bit-Modus)."""
        timing.sleep_ms(50)
        self._out(bytes((self._bl,)))
        self._write4(0x30)
        timing.sleep_ms(5)
        self._write4(0x30)
        timing.sleep_ms(1)
        self._write4(0x30)
        timing.sleep_ms(1)
        self._write4(0x20)          # 4-Bit-Modus
        timing.sleep_ms(1)
        self.command(CMD_FUNCTION | 0x08)    # 4 Bit, 2 Zeilen, 5x8
        self.command(CMD_DISPLAY)            # aus
        self.command(CMD_CLEAR)
        self.command(CMD_ENTRY | ENTRY_LEFT)
        self._display = DISPLAY_ON
        self._entry = ENTRY_LEFT
        self.command(CMD_DISPLAY | self._display)

    def command(self, cmd):
        """Einen Befehl (RS=0) senden."""
        self._send(bytes((cmd & 0xFF,)), 0)
        if cmd in (CMD_CLEAR, CMD_HOME, 0x03):
            timing.sleep_ms(2)   # Clear/Home brauchen ~1,6 ms

    def write_data(self, data):
        """Datenbytes (RS=1) senden: Zeichencodes oder CGRAM-Daten."""
        if isinstance(data, int):
            data = bytes((data & 0xFF,))
        if data:
            self._send(data, RS)

    def set_pos(self, col, row):
        self.command(CMD_DDRAM | (self.offsets[row] + col))

    def set_cgram(self, slot, glyph):
        """Eigenes Zeichen (8 Zeilen à 5 Bit) in Speicherplatz 0..7 laden."""
        self.command(CMD_CGRAM | ((slot & 7) << 3))
        g = bytes(glyph)
        if len(g) < 8:
            g = g + bytes(8 - len(g))
        self.write_data(bytes(b & 0x1F for b in g[:8]))

    def backlight(self, on):
        self._bl = BL if on else 0
        self._out(bytes((self._bl,)))

    def display_control(self, display=True, cursor=False, blink=False):
        v = 0
        if display:
            v |= DISPLAY_ON
        if cursor:
            v |= CURSOR_ON
        if blink:
            v |= BLINK_ON
        if v != self._display:
            self._display = v
            self.command(CMD_DISPLAY | v)

    def entry_mode(self, left_to_right=True, autoscroll=False):
        v = (ENTRY_LEFT if left_to_right else 0) | (ENTRY_SHIFT if autoscroll else 0)
        self._entry = v
        self.command(CMD_ENTRY | v)

    def shift_display(self, right=False):
        self.command(CMD_SHIFT | 0x08 | (0x04 if right else 0))

    def clear(self):
        self.command(CMD_CLEAR)

    def home(self):
        self.command(CMD_HOME)
