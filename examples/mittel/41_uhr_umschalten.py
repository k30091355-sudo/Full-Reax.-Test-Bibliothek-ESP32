# 41 – Uhr mit drei Ansichten: OK schaltet um (Uhrzeit, Datum, Temperatur)
#
# LCD und Uhrzeitmodul (DS3231) an SDA 21 / SCL 22, Tasten wie immer.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
import lcdlib
from lcdlib import rtc

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

ansicht = 0                                    # 0 = Uhrzeit, 1 = Datum, 2 = Temperatur
lcdlib.print_center(3, "OK = umschalten")

while True:
    if lcdlib.button_pressed("ok"):
        ansicht = (ansicht + 1) % 3
    if ansicht == 0:
        lcdlib.print_center(0, "UHRZEIT")
        lcdlib.print_center(1, rtc.time_str())
    elif ansicht == 1:
        lcdlib.print_center(0, "DATUM")
        lcdlib.print_center(1, rtc.weekday_name(short=True) + " " + rtc.date_str())
    else:
        lcdlib.print_center(0, "TEMPERATUR")
        lcdlib.clear_line(1)
        lcdlib.temperature(rtc.temperature(), 7, 1)
    lcdlib.sleep_ms(100)
