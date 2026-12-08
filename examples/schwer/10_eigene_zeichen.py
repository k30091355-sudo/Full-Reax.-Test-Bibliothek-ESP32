# 10 – Eigene Zeichen
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)

# a) fester Speicherplatz 0..7 (wie bei Arduino)
herz = [0b00000,
        0b01010,
        0b11111,
        0b11111,
        0b01110,
        0b00100,
        0b00000,
        0b00000]
lcdlib.create_char(0, herz)
lcdlib.print_at(0, 0, "ICH ")
lcdlib.write_char(0)
lcdlib.print(" ESP32")

# b) benannte Zeichen – die Bibliothek verteilt die 8 Plätze selbst
lcdlib.define_glyph("smiley", [0, 0b01010, 0b01010, 0, 0b10001, 0b01110, 0, 0])
lcdlib.write_glyph("smiley", 0, 1)

# c) eingebaute Symbole
x = 0
for name in ("bell", "lock", "check", "wifi", "thermo", "bat0", "bat3", "bat5"):
    lcdlib.write_glyph(name, x, 2)
    x += 2
print("Eingebaute Symbole:", lcdlib.glyph_names())
