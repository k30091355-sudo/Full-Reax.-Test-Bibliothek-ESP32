# lcdlib/core/glyphs.py
# Pixelmuster (5x8) für eigene Zeichen.
#
# Ein Zeichen-LCD hat nur 8 Speicherplätze für eigene Zeichen. Die
# Bibliothek verwaltet diese Plätze automatisch (siehe renderer.py).
#
# Glyphennamen:
#   "Ä", "Ö", "Ü", ...    eigene Zeichen
#   "inv:A"               "A" invertiert (heller Hintergrund = Markierung)
#
# Jede Zeile ist ein Byte, die unteren 5 Bit sind die Pixel (Bit 4 = links).

# Standard-5x7-Schrift (wie im LCD-ROM), nur für Zeichen, die invertiert
# dargestellt werden müssen (Tastatur, Zahlen, Pfeile ...).
_FONT = {
    "A": b"\x0e\x11\x11\x11\x1f\x11\x11",
    "B": b"\x1e\x11\x11\x1e\x11\x11\x1e",
    "C": b"\x0e\x11\x10\x10\x10\x11\x0e",
    "D": b"\x1c\x12\x11\x11\x11\x12\x1c",
    "E": b"\x1f\x10\x10\x1e\x10\x10\x1f",
    "F": b"\x1f\x10\x10\x1e\x10\x10\x10",
    "G": b"\x0e\x11\x10\x17\x11\x11\x0f",
    "H": b"\x11\x11\x11\x1f\x11\x11\x11",
    "I": b"\x0e\x04\x04\x04\x04\x04\x0e",
    "J": b"\x07\x02\x02\x02\x02\x12\x0c",
    "K": b"\x11\x12\x14\x18\x14\x12\x11",
    "L": b"\x10\x10\x10\x10\x10\x10\x1f",
    "M": b"\x11\x1b\x15\x15\x11\x11\x11",
    "N": b"\x11\x11\x19\x15\x13\x11\x11",
    "O": b"\x0e\x11\x11\x11\x11\x11\x0e",
    "P": b"\x1e\x11\x11\x1e\x10\x10\x10",
    "Q": b"\x0e\x11\x11\x11\x15\x12\x0d",
    "R": b"\x1e\x11\x11\x1e\x14\x12\x11",
    "S": b"\x0f\x10\x10\x0e\x01\x01\x1e",
    "T": b"\x1f\x04\x04\x04\x04\x04\x04",
    "U": b"\x11\x11\x11\x11\x11\x11\x0e",
    "V": b"\x11\x11\x11\x11\x11\x0a\x04",
    "W": b"\x11\x11\x11\x15\x15\x15\x0a",
    "X": b"\x11\x11\x0a\x04\x0a\x11\x11",
    "Y": b"\x11\x11\x11\x0a\x04\x04\x04",
    "Z": b"\x1f\x01\x02\x04\x08\x10\x1f",
    "0": b"\x0e\x11\x13\x15\x19\x11\x0e",
    "1": b"\x04\x0c\x04\x04\x04\x04\x0e",
    "2": b"\x0e\x11\x01\x02\x04\x08\x1f",
    "3": b"\x1f\x02\x04\x02\x01\x11\x0e",
    "4": b"\x02\x06\x0a\x12\x1f\x02\x02",
    "5": b"\x1f\x10\x1e\x01\x01\x11\x0e",
    "6": b"\x06\x08\x10\x1e\x11\x11\x0e",
    "7": b"\x1f\x01\x02\x04\x08\x08\x08",
    "8": b"\x0e\x11\x11\x0e\x11\x11\x0e",
    "9": b"\x0e\x11\x11\x0f\x01\x02\x0c",
    "-": b"\x00\x00\x00\x1f\x00\x00\x00",
    "<": b"\x02\x04\x08\x10\x08\x04\x02",
    ">": b"\x08\x04\x02\x01\x02\x04\x08",
    ".": b"\x00\x00\x00\x00\x00\x0c\x0c",
    ",": b"\x00\x00\x00\x00\x0c\x04\x08",
    ":": b"\x00\x0c\x0c\x00\x0c\x0c\x00",
    "_": b"\x00\x00\x00\x00\x00\x00\x1f",
    "*": b"\x00\x04\x15\x0e\x15\x04\x00",
    "+": b"\x00\x04\x04\x1f\x04\x04\x00",
    "?": b"\x0e\x11\x01\x02\x04\x00\x04",
    "!": b"\x04\x04\x04\x04\x04\x00\x04",
    "/": b"\x00\x01\x02\x04\x08\x10\x00",
    " ": b"\x00\x00\x00\x00\x00\x00\x00",
    "ß": b"\x0e\x11\x11\x16\x11\x11\x16",
}

# Eigene Zeichen, die nicht im ROM des LCDs vorhanden sind (8 Zeilen).
_SPECIAL = {
    # Deutsche Großbuchstaben mit Umlaut
    "Ä": b"\x0a\x00\x0e\x11\x1f\x11\x11\x00",
    "Ö": b"\x0a\x00\x0e\x11\x11\x11\x0e\x00",
    "Ü": b"\x0a\x00\x11\x11\x11\x11\x0e\x00",
    # Zeichen, die im A00-ROM an ihrer ASCII-Stelle fehlen
    "\\": b"\x00\x10\x08\x04\x02\x01\x00\x00",
    "~": b"\x00\x00\x08\x15\x02\x00\x00\x00",
    # Rücktaste (2 Zellen): Spitze links + Kasten mit X, aus Strichen geformt
    "bs_l": b"\x03\x04\x08\x10\x08\x04\x03\x00",
    "bs_r": b"\x1f\x01\x0b\x05\x0b\x01\x1f\x00",
    # Leertaste: ␣
    "space": b"\x00\x00\x00\x00\x11\x11\x1f\x00",
    # Scrollpfeile für Menüs
    "up": b"\x04\x0e\x1f\x04\x04\x00\x00\x00",
    "down": b"\x00\x00\x04\x04\x1f\x0e\x04\x00",
    # Fortschrittsbalken: 1..4 Pixelspalten gefüllt
    "bar1": b"\x10\x10\x10\x10\x10\x10\x10\x10",
    "bar2": b"\x18\x18\x18\x18\x18\x18\x18\x18",
    "bar3": b"\x1c\x1c\x1c\x1c\x1c\x1c\x1c\x1c",
    "bar4": b"\x1e\x1e\x1e\x1e\x1e\x1e\x1e\x1e",
    # Häkchen, Glocke, Herz, Schloss
    "check": b"\x00\x01\x03\x16\x1c\x08\x00\x00",
    "bell": b"\x04\x0e\x0e\x0e\x1f\x00\x04\x00",
    "heart": b"\x00\x0a\x1f\x1f\x0e\x04\x00\x00",
    "lock": b"\x0e\x11\x11\x1f\x1b\x1b\x1f\x00",
    "wifi": b"\x00\x0e\x11\x04\x0a\x00\x04\x00",
    "thermo": b"\x04\x0a\x0a\x0e\x0e\x1f\x1f\x0e",
    "deg": b"\x06\x09\x09\x06\x00\x00\x00\x00",
}

# Batterie in 6 Stufen (bat0 = leer ... bat5 = voll)
for _lvl in range(6):
    _rows = [0x0e, 0x1b]
    for _r in range(5):
        # Zeile 2..6 von unten füllen
        _rows.append(0x1f if (4 - _r) < _lvl else 0x11)
    _rows.append(0x1f)
    _SPECIAL["bat" + str(_lvl)] = bytes(_rows)

# Ersatzzeichen (ROM-Code), wenn kein Speicherplatz frei ist.
FALLBACK = {
    "Ä": 0xE1, "Ö": 0xEF, "Ü": 0xF5,      # kleine Umlaute aus dem ROM
    "\\": 0x2F, "~": 0x2D,
    "bs_l": 0x7F, "bs_r": 0x20,
    "space": 0x5F,
    "up": 0x5E, "down": 0x76,
    "bar1": 0x20, "bar2": 0x20, "bar3": 0xFF, "bar4": 0xFF,
    "check": 0x76, "bell": 0x21, "heart": 0x2A, "lock": 0x2A,
    "wifi": 0x57, "thermo": 0x54, "deg": 0xDF,
    "bat0": 0x5B, "bat1": 0x5B, "bat2": 0x5B, "bat3": 0xFF, "bat4": 0xFF, "bat5": 0xFF,
}

_user = {}


def define(name, glyph):
    """Eigenes benanntes Zeichen festlegen (8 Zeilen à 5 Bit)."""
    g = bytes(glyph)
    if len(g) < 8:
        g = g + bytes(8 - len(g))
    _user[name] = bytes(b & 0x1F for b in g[:8])


def get(name):
    """Pixelmuster zu einem Glyphennamen oder None."""
    g = _user.get(name)
    if g is not None:
        return g
    if name.startswith("inv:"):
        base = get(name[4:])
        if base is None:
            return None
        return bytes((~b) & 0x1F for b in base)
    g = _SPECIAL.get(name)
    if g is not None:
        return g
    g = _FONT.get(name)
    if g is not None:
        return g + b"\x00"
    return None


def names():
    """Alle eingebauten Glyphennamen (für die Dokumentation)."""
    return sorted(list(_SPECIAL.keys()))
