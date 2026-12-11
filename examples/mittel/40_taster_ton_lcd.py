# 40 – Mini-Klavier: Taste halten = Ton, das LCD zeigt die Note
#
# Lautsprecher (über Transistor/PAM8403) oder Piezo an GPIO 4.
# Die fünf Tasten wie immer gegen GND.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
import lcdlib
from lcdlib import tone, noTone

LAUTSPRECHER = 4

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

# Taste: (Notenname, Frequenz in Hz)
NOTEN = {"left": ("C", 262), "down": ("D", 294), "ok": ("E", 330),
         "up": ("F", 349), "right": ("G", 392)}

lcdlib.print_center(0, "MINI-KLAVIER")
lcdlib.print_center(3, "Taste halten = Ton")
gerade = None                                 # welche Taste spielt gerade?

while True:
    gedrueckt = None
    for taste in NOTEN:
        if lcdlib.button_held(taste):
            gedrueckt = taste
    if gedrueckt != gerade:                   # nur bei einer Änderung etwas tun
        if gedrueckt is None:
            noTone(LAUTSPRECHER)
            lcdlib.print_center(1, "")
        else:
            name, frequenz = NOTEN[gedrueckt]
            tone(LAUTSPRECHER, frequenz)
            lcdlib.print_center(1, "Note " + name + " (" + str(frequenz) + " Hz)")
        gerade = gedrueckt
    lcdlib.sleep_ms(5)
