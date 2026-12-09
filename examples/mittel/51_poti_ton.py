# 51 – Drehregler (Poti) als Tonregler: Balken auf dem LCD, OK = Ton an/aus
#
# Poti: äußere Beine an 3V3 und GND, Mitte an GPIO 34.  Piezo an GPIO 4.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from machine import ADC, Pin
import lcdlib
from lcdlib import piezo

PIEZO = 4
poti = ADC(Pin(34))
poti.atten(ADC.ATTN_11DB)              # ganzer Bereich 0 – 3,3 V

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

ton_an = False
lcdlib.print_center(0, "POTI-TON")
lcdlib.print_line(3, "OK = Ton an/aus")

while True:
    prozent = poti.read_u16() * 100 // 65535
    frequenz = 200 + prozent * 18              # 200 ... 2000 Hz
    lcdlib.progress(prozent, 100, row=1)
    lcdlib.print_center(2, "{} Hz".format(frequenz))
    if lcdlib.button_pressed("ok"):
        ton_an = not ton_an
    if ton_an:
        piezo.an(PIEZO, frequenz)              # neue Tonhöhe – sofort
    else:
        piezo.aus(PIEZO)
    lcdlib.sleep_ms(50)
