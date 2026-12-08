# 23 – Emojis auf ZWEI OLEDs nebeneinander (geht auch mit einem)
#
# Zwei OLEDs sind EINE breite Fläche (256 x 64 Punkte). Ein Emoji ohne
# Position steht genau in der Mitte: die linke Hälfte am rechten Rand des
# linken OLEDs, die rechte Hälfte am linken Rand des rechten OLEDs.
#
# Verkabelung: beide OLEDs an SDA 21 / SCL 22, eins mit Adresse 0x3C, das
# andere mit 0x3D (Widerstand auf der Rückseite umlöten) – oder das zweite
# an eigene Pins: oled.init(sda2=18, scl2=19). Alles in docs/OLED.md
from time import sleep
from lcdlib import oled

oled.info()                     # zeigt in Thonny, welche OLEDs gefunden wurden
oled.emojis()                   # zeigt alle Emoji-Namen

# Ein Smiley groß über die Mitte
for name in ("glücklich", "mittel", "traurig"):
    oled.emoji(name)
    sleep(1)

# Zwinkern: zwei Bilder schnell abwechseln
for _ in range(3):
    oled.emoji("glücklich")
    sleep(0.6)
    oled.emoji("zwinkern")
    sleep(0.3)

# Herz über die Mitte, links und rechts noch ein kleines
oled.clear()
oled.emoji("herz")
oled.emoji("herz", x=10, y=16, size=32)
oled.emoji("herz", x=214, y=16, size=32)
sleep(2)

# Auf jedem OLED ein eigenes Emoji (display=1 links, display=2 rechts)
oled.clear()
oled.emoji("daumen_hoch", display=1)
oled.emoji("pokal", display=2)
sleep(2)

# Emoji mit Text
oled.clear()
oled.emoji("stern", size=48, y=0)
oled.print_line(7, "Super gemacht!", align="center")
