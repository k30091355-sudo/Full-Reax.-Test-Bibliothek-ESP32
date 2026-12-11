# 53 – Große Uhr auf dem OLED (Uhrzeitmodul), kein LCD nötig
#
# OLED (SSD1306) und Uhrzeitmodul an SDA 21 / SCL 22, beide an 3V3 und GND.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from time import sleep
from lcdlib import oled, rtc

alte_sekunde = -1
while True:
    s = rtc.gets()
    if s != alte_sekunde:                         # nur einmal pro Sekunde zeichnen
        oled.print_line(0, rtc.weekday_name(), align="center")
        # size=2: doppelt so groß, die Zeilen zählen dann 0 bis 3 (Zeile 1 = Mitte)
        oled.print_line(1, rtc.time_str(), align="center", size=2)
        oled.print_line(6, rtc.date_str(), align="center")
        alte_sekunde = s
    sleep(0.1)
