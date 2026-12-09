# 42 – Wecker: Weckzeit mit den Tasten stellen, um diese Uhrzeit piept es
#
# LCD + Uhrzeitmodul an SDA 21 / SCL 22, Piezo an GPIO 4, Tasten wie immer.
# Stellen: ↑/↓ = +1/−1,  ←/→ = −10/+10,  OK = fertig.
import lcdlib
from lcdlib import rtc, piezo

PIEZO = 4

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

stunde = lcdlib.counter("WECKEN UM: STUNDE", rtc.geth(), 0, 23)
minute = lcdlib.counter("WECKEN UM: MINUTE", 0, 0, 59)
weckzeit = "{:02d}:{:02d}".format(stunde, minute)

lcdlib.clear()
lcdlib.print_line(0, "Wecker: " + weckzeit)
while rtc.time_str(seconds=False) != weckzeit:
    lcdlib.print_line(1, "Jetzt:  " + rtc.time_str())
    lcdlib.sleep_ms(200)

# Weckzeit erreicht: piepen, bis OK gedrückt wird
lcdlib.print_center(2, "AUFSTEHEN!")
lcdlib.print_center(3, "OK = aus")
while not lcdlib.button_pressed("ok"):
    piezo.alarm(PIEZO, mal=2)
    lcdlib.sleep_ms(400)
piezo.aus(PIEZO)

lcdlib.clear()
lcdlib.print_center(1, "Guten Morgen!")
