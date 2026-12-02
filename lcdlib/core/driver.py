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

# --- PCF8574-Bits (Standardbelegung) ----------------------------------------
RS = 0x01
RW = 0x02
EN = 0x04
BL = 0x08

# Standard-Pinbelegung des PCF8574: Bitnummer je LCD-Signal.
# Manche Adapter (z. B. ältere "LCM1602"-Varianten oder Eigenbauten) sind
# anders verdrahtet -> init(..., pin_map={...}) bzw. pin_map="ALT".
PIN_MAP_STANDARD = {"rs": 0, "rw": 1, "en": 2, "bl": 3, "d4": 4, "d5": 5, "d6": 6, "d7": 7}
PIN_MAPS = {
    "STANDARD": PIN_MAP_STANDARD,
    # Verbreitete Alternative (z. B. "Sainsmart/YwRobot alt", DFRobot v1)
    "ALT": {"rs": 6, "rw": 5, "en": 4, "bl": 7, "d4": 0, "d5": 1, "d6": 2, "d7": 3},
}


def resolve_pin_map(pin_map):
    if pin_map is None:
        return PIN_MAP_STANDARD
    if isinstance(pin_map, str):
        m = PIN_MAPS.get(pin_map.upper())
        if m is None:
            raise LCDError("Unbekannte pin_map '{}'. Erlaubt: {} oder ein dict.".format(
                pin_map, ", ".join(PIN_MAPS)))
        return m
    m = dict(PIN_MAP_STANDARD)
    m.update(pin_map)
    bits = [m[k] for k in ("rs", "rw", "en", "bl", "d4", "d5", "d6", "d7")]
    if sorted(bits) != list(range(8)):
        raise LCDError("pin_map muss jedem Signal ein anderes Bit 0..7 zuordnen.")
    return m


def row_offsets(cols, rows):
    """DDRAM-Startadressen der Zeilen (abhängig von der Displaygröße)."""
    if rows == 4 and cols == 16:
        return (0x00, 0x40, 0x10, 0x50)
    return (0x00, 0x40, 0x14, 0x54)


class HD44780:
    """Direkte Ansteuerung des LCD-Controllers."""

    def __init__(self, i2c, address, cols, rows, backlight=True, pin_map=None,
                 backlight_active_low=False, retries=2):
        self.i2c = i2c
        self.address = address
        self.cols = cols
        self.rows = rows
        self.offsets = row_offsets(cols, rows)
        self.retries = retries
        self.errors = 0               # Anzahl I²C-Fehler (Statistik)
        m = resolve_pin_map(pin_map)
        self._rs_bit = 1 << m["rs"]
        self._en_bit = 1 << m["en"]
        self._bl_bit = 1 << m["bl"]
        self._bl_low = backlight_active_low
        # Nibble (0..15) -> Portbits der Datenleitungen D4..D7
        dbits = (m["d4"], m["d5"], m["d6"], m["d7"])
        self._nib = bytearray(16)
        for v in range(16):
            out = 0
            for i in range(4):
                if v & (1 << i):
                    out |= 1 << dbits[i]
            self._nib[v] = out
        self._bl = 0
        self._set_bl(backlight)
        self._display = DISPLAY_ON
        self._entry = ENTRY_LEFT
        self.init()

    # ---------------------------------------------------------------- intern
    def _set_bl(self, on):
        on = bool(on)
        self._bl = self._bl_bit if (on != self._bl_low) else 0

    def _out(self, data):
        # Bei einem kurzen Störimpuls (Wackelkontakt, lange Kabel) wird
        # automatisch erneut gesendet, bevor ein Fehler gemeldet wird.
        for attempt in range(self.retries + 1):
            try:
                self.i2c.writeto(self.address, data)
                return
            except OSError:
                self.errors += 1
                if attempt < self.retries:
                    timing.sleep_ms(2)
        raise LCDError(
            "Keine Antwort vom LCD an Adresse 0x{:02X}.\n"
            "Verkabelung (SDA/SCL/VCC/GND) prüfen.".format(self.address))

    def _nibble_bytes(self, out, i, value, rs):
        # High-Nibble, dann Low-Nibble; jeweils mit E=1 und dann E=0.
        base = self._bl | (self._rs_bit if rs else 0)
        hi = self._nib[(value >> 4) & 0x0F] | base
        lo = self._nib[value & 0x0F] | base
        en = self._en_bit
        out[i] = hi | en
        out[i + 1] = hi
        out[i + 2] = lo | en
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
        v = self._nib[(nibble >> 4) & 0x0F] | self._bl
        self._out(bytes((v | self._en_bit, v)))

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
        self._send(bytes((cmd & 0xFF,)), False)
        if cmd in (CMD_CLEAR, CMD_HOME, 0x03):
            # Datenblatt: 1,52 ms; langsame Nachbauten (3,3 V) brauchen mehr
            timing.sleep_ms(3)

    def write_data(self, data):
        """Datenbytes (RS=1) senden: Zeichencodes oder CGRAM-Daten."""
        if isinstance(data, int):
            data = bytes((data & 0xFF,))
        if data:
            self._send(data, True)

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
        self._set_bl(on)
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
