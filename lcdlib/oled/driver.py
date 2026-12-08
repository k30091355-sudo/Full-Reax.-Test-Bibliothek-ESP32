# lcdlib/oled/driver.py
# Treiber für ein OLED mit SSD1306 (0,96") oder SH1106 (1,3") am I²C-Bus.
# Er schickt nur Ausschnitte (eine Seite = 8 Punkte hoch), die sich
# geändert haben – das spart Zeit und flackert nicht.

from ..core.errors import report as _lcd_report

CHIPS = ("SSD1306", "SH1106")


class OLED:
    def __init__(self, i2c, address=0x3C, chip="SSD1306", width=128, height=64, flip=False,
                 name="OLED"):
        chip = str(chip).upper()
        if chip not in CHIPS:
            raise ValueError("OLED-Typ '{}' unbekannt. Möglich: SSD1306, SH1106.".format(chip))
        if height not in (32, 64):
            raise ValueError("OLED-Höhe muss 32 oder 64 sein (nicht {}).".format(height))
        self.i2c = i2c
        self.address = address
        self.chip = chip
        self.width = width
        self.height = height
        self.pages = height // 8
        self.name = name
        self.flipped = bool(flip)
        self.failed = False
        self._writev = getattr(i2c, "writevto", None)
        self.setup()

    # -------------------------------------------------- Übertragung
    def _ok(self):
        if self.failed:
            self.failed = False

    def _fail(self, e):
        if not self.failed:
            self.failed = True
            _lcd_report("{} (Adresse 0x{:02X}) antwortet nicht ({}).\n"
                   "Kabel SDA/SCL, VCC und GND prüfen.".format(self.name, self.address, e),
                        "OLED-FEHLER")

    def cmd(self, *codes):
        try:
            self.i2c.writeto(self.address, bytes((0x00,) + codes))
            self._ok()
            return True
        except OSError as e:
            self._fail(e)
            return False

    def data(self, buf):
        try:
            if self._writev is not None:
                self._writev(self.address, (b"\x40", buf))
            else:
                self.i2c.writeto(self.address, b"\x40" + bytes(buf))
            self._ok()
            return True
        except OSError as e:
            self._fail(e)
            return False

    # -------------------------------------------------- Einstellungen
    def setup(self):
        h = self.height
        seg, com = (0xA0, 0xC0) if self.flipped else (0xA1, 0xC8)
        if self.chip == "SSD1306":
            return self.cmd(0xAE, 0xD5, 0x80, 0xA8, h - 1, 0xD3, 0x00, 0x40,
                            0x8D, 0x14, 0x20, 0x00, seg, com,
                            0xDA, 0x12 if h == 64 else 0x02, 0x81, 0xCF,
                            0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0x2E, 0xAF)
        return self.cmd(0xAE, 0xD5, 0x80, 0xA8, h - 1, 0xD3, 0x00, 0x40,
                        0xAD, 0x8B, seg, com, 0xDA, 0x12, 0x81, 0x80,
                        0xD9, 0x22, 0xDB, 0x35, 0xA4, 0xA6, 0xAF)

    def on(self):
        return self.cmd(0xAF)

    def off(self):
        return self.cmd(0xAE)

    def contrast(self, value):
        return self.cmd(0x81, max(0, min(255, int(value))))

    def invert(self, on=True):
        return self.cmd(0xA7 if on else 0xA6)

    def flip(self, on=True):
        self.flipped = bool(on)
        return self.cmd(*((0xA0, 0xC0) if self.flipped else (0xA1, 0xC8)))

    # -------------------------------------------------- Bild schicken
    def write(self, page, col, buf):
        """Ausschnitt einer Seite (8 Punkte hoch) ab Spalte col schreiben."""
        if self.chip == "SSD1306":
            ok = self.cmd(0x21, col, col + len(buf) - 1, 0x22, page, page)
        else:
            c = col + 2                     # SH1106: sichtbarer Bereich beginnt bei Spalte 2
            ok = self.cmd(0xB0 | page, c & 0x0F, 0x10 | (c >> 4))
        return ok and self.data(buf)
