# 50 – Thermometer mit kleinstem und größtem Wert (Sensor im DS3231)
#
# Das Uhrzeitmodul DS3231 hat einen Temperatursensor eingebaut.
# ← = Min/Max zurücksetzen.  Stoppen: in Thonny auf den roten Stopp-Knopf.
import lcdlib
from lcdlib import rtc

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

kleinste = None
groesste = None
lcdlib.print_center(0, "THERMOMETER")

while True:
    if lcdlib.button_pressed("left"):          # neu anfangen
        kleinste = None
        groesste = None
    t = rtc.temperature()
    if kleinste is None or t < kleinste:
        kleinste = t
    if groesste is None or t > groesste:
        groesste = t
    lcdlib.temperature(t, 6, 1)
    lcdlib.print_at(0, 2, "Min: {:5.1f}".format(kleinste))
    lcdlib.print_at(0, 3, "Max: {:5.1f}".format(groesste))
    lcdlib.sleep_ms(1000)
