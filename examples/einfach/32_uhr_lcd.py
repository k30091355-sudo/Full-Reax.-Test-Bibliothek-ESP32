# 32 – Datum und Uhrzeit vom Uhrzeitmodul auf dem LCD
#
# LCD und Uhrzeitmodul hängen beide an SDA 21 / SCL 22.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
import lcdlib
from lcdlib import rtc

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)

while True:
    lcdlib.print_center(0, rtc.weekday_name())     # z. B. "Donnerstag"
    lcdlib.print_center(1, rtc.date_str())         # z. B. "03.12.2026"
    lcdlib.print_center(2, rtc.time_str())         # z. B. "14:30:05"
    lcdlib.sleep_ms(200)
