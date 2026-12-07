# 20 – Abspann: Text läuft von unten nach oben durch
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
lcdlib.map_char("♥", "heart")

lcdlib.credits([
    "Reax-Test",
    "",
    "Programmiert",
    "mit lcdlib",
    "",
    "Danke fürs",
    "Mitmachen! ♥",
], speed=0.7)                      # 0,7 Sekunden pro Zeile, Taste = abbrechen

lcdlib.print_center(1, "ENDE")
