# 26 – Uhrzeit vom Uhrzeitmodul in der Konsole anzeigen (kein LCD nötig)
#
# Modul (z. B. DS3231):  + -> 3V3,  D -> GPIO 21,  C -> GPIO 22,  − -> GND
# Die Uhrzeit erscheint unten in Thonny (Kommandozeile/Shell).
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from time import sleep
from lcdlib import rtc

alte_sekunde = -1

while True:
    h = rtc.geth()
    m = rtc.getm()
    s = rtc.gets()
    if s != alte_sekunde:                       # nur wenn eine neue Sekunde da ist
        print("{:02d}:{:02d}:{:02d}".format(h, m, s))
        alte_sekunde = s
    sleep(0.1)
