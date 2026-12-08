# 22 – Text auf dem OLED (ein oder zwei OLEDs, SSD1306 oder SH1106)
#
# Verkabelung OLED:  VCC -> 3V3,  GND -> GND,  SDA -> GPIO 21,  SCL -> GPIO 22
# (am selben Bus wie das LCD – das geht problemlos)
# Zwei OLEDs nebeneinander: siehe docs/OLED.md
from time import sleep
from lcdlib import oled

oled.print("Hallo!")                    # wie print(), nur auf dem OLED
oled.print("Umlaute: äöü ÄÖÜ ß")
oled.print("Zeichen: ♥ ☺ ★ ✓ ° €")
oled.print("Groß:", size=2)             # doppelt so groß
sleep(3)

oled.clear()
oled.print_line(0, "Zeile 0 links")
oled.print_line(1, "Mitte", align="center")
oled.print_line(2, "rechts", align="right")
oled.print_line(3, " umgedreht ", align="center", invert=True)
oled.print_line(2, "Punkte: 7", size=2)          # size=2: Zeilen 0 bis 3
sleep(3)

# Zahl hochzählen: print_line schreibt die Zeile jedes Mal neu
oled.clear()
for i in range(11):
    oled.print_line(1, "Zähler: {}".format(i), align="center", size=2)
    sleep(0.2)

# Text an eine genaue Stelle (in Punkten); None = Mitte
oled.print_at(None, 50, "Fertig {glücklich}")
