# lcdlib/core/charset.py
# Umwandlung von Python-Zeichen (Unicode) in LCD-Zeichencodes.
#
# Ein LCD-Controller hat einen festen Zeichensatz im ROM. Die meisten
# I²C-LCDs haben das ROM "A00" (Japanisch/Standard). Dort gibt es
#   ä ö ü ß ° µ → ←  ... aber KEINE großen Umlaute Ä Ö Ü.
# Die großen Umlaute werden deshalb als eigene Zeichen erzeugt,
# ebenso ↑ ↓ ♥ ✓.
#
# Zellwerte:
#   int  -> fester ROM-Zeichencode (0..255)
#   str  -> Name eines eigenen Zeichens (siehe glyphs.py)
#
# Zeichensatz-Modi (lcdlib.set_charset(...)):
#   "GERMAN" (Standard): Ä Ö Ü als eigene Zeichen, ä ö ü ß aus dem ROM
#   "ROM":    keine eigenen Zeichen, Ä Ö Ü werden als ä ö ü angezeigt
#   "ASCII":  nur einfache Zeichen, Ä->A, ä->a, ß->s
#   "CUSTOM": wie GERMAN, plus eigene Zuordnungen über map_char()

from .errors import LCDError

# Sonderzeichen im A00-ROM
ROM_A00 = {
    "ä": 0xE1, "ö": 0xEF, "ü": 0xF5, "ß": 0xE2,
    "°": 0xDF, "µ": 0xE4, "→": 0x7E, "←": 0x7F,
    "·": 0xA5, "÷": 0xFD, "π": 0xF7, "Σ": 0xF6, "Ω": 0xF4,
    "√": 0xE8, "∞": 0xF3, "█": 0xFF, "¥": 0x5C, "α": 0xE0,
    "ε": 0xE3, "σ": 0xE5, "ρ": 0xE6, "θ": 0xF2, "¢": 0xEC,
}

_ASCII_FALLBACK = {
    "Ä": "A", "Ö": "O", "Ü": "U", "ä": "a", "ö": "o", "ü": "u", "ß": "s",
    "°": "o", "µ": "u", "→": ">", "←": "<", "█": "#",
    "↑": "^", "↓": "v", "♥": "*", "✓": "+",
}

# Zeichen, die es im ROM nicht gibt: werden als eigene Zeichen erzeugt
# (wie Ä Ö Ü). Im Modus "ROM" stattdessen das einfache Ersatzzeichen.
_GLYPH_CHARS = {"↑": "up", "↓": "down", "♥": "heart", "✓": "check"}

QUESTION = 0x3F


class Charset:
    MODES = ("GERMAN", "ROM", "ASCII", "CUSTOM")

    def __init__(self, mode="GERMAN", rom="A00"):
        self.custom = {}
        self.set_mode(mode, rom)

    def set_mode(self, mode="GERMAN", rom=None):
        mode = str(mode).upper()
        if mode not in self.MODES:
            raise LCDError("Unbekannter Zeichensatz '{}'. Erlaubt: {}".format(
                mode, ", ".join(self.MODES)))
        self.mode = mode
        if rom is not None:
            rom = str(rom).upper()
            if rom not in ("A00", "A02"):
                raise LCDError("ROM muss 'A00' oder 'A02' sein.")
            self.rom = rom

    def map_char(self, ch, target):
        """Eigene Zuordnung: Zeichen -> ROM-Code (int) oder Glyphenname (str)."""
        self.custom[ch] = target

    def cell(self, ch):
        """Zellwert für ein einzelnes Zeichen."""
        if ch in self.custom:
            return self.custom[ch]
        o = ord(ch)
        if self.mode == "ASCII":
            if 0x20 <= o <= 0x7D and ch != "\\":
                return o
            fb = _ASCII_FALLBACK.get(ch)
            return ord(fb) if fb else QUESTION
        if ch in _GLYPH_CHARS:
            if self.mode == "ROM":
                return ord(_ASCII_FALLBACK[ch])
            return _GLYPH_CHARS[ch]
        if self.rom == "A02":
            # A02 ist weitgehend Latin-1: Umlaute an ihrer Unicode-Stelle.
            if 0x20 <= o <= 0x7E or 0xA0 <= o <= 0xFF:
                return o
            return ROM_A00.get(ch, QUESTION) if ch in ("→", "←") else QUESTION
        # A00
        if 0x20 <= o <= 0x7D:
            if ch == "\\":
                return "\\" if self.mode != "ROM" else 0x2F
            return o
        if ch == "~":
            return "~" if self.mode != "ROM" else 0x2D
        if ch in ("Ä", "Ö", "Ü"):
            if self.mode == "ROM":
                return {"Ä": 0xE1, "Ö": 0xEF, "Ü": 0xF5}[ch]
            return ch
        code = ROM_A00.get(ch)
        if code is not None:
            return code
        if o < 8:
            return o          # Speicherplätze eigener Zeichen direkt
        return QUESTION

    def cells(self, text):
        return [self.cell(c) for c in text]
