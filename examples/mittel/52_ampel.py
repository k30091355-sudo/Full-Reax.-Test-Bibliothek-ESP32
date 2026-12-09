# 52 – Fußgängerampel: Taster drücken, dann wird es für Fußgänger grün
#
# LEDs (je mit 220 Ω): rot GPIO 16, gelb GPIO 17, grün GPIO 18.
# Fußgänger-Taster: GPIO 27 gegen GND.  Piezo an GPIO 4 (tickt bei Grün).
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from machine import Pin
import lcdlib
from lcdlib import piezo

PIEZO = 4
rot = Pin(16, Pin.OUT)
gelb = Pin(17, Pin.OUT)
gruen = Pin(18, Pin.OUT)
taster = Pin(27, Pin.IN, Pin.PULL_UP)

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)


def auto_ampel(r, g, gr, text):
    rot.value(r)
    gelb.value(g)
    gruen.value(gr)
    lcdlib.print_line(0, "Autos: " + text)


while True:
    auto_ampel(0, 0, 1, "GRÜN")
    lcdlib.print_line(1, "Fußgänger: ROT")
    lcdlib.print_line(3, "Taster drücken!")
    while taster.value() == 1:              # warten auf den Taster
        lcdlib.sleep_ms(20)
    lcdlib.print_line(3, "Signal kommt ...")
    lcdlib.sleep_ms(2000)
    auto_ampel(0, 1, 0, "GELB")
    lcdlib.sleep_ms(2000)
    auto_ampel(1, 0, 0, "ROT")
    lcdlib.sleep_ms(1000)
    lcdlib.print_line(1, "Fußgänger: GRÜN")
    for sekunde in range(8, 0, -1):         # 8 s grün, Piezo tickt
        lcdlib.print_line(3, "Noch {} s".format(sekunde))
        piezo.piep(PIEZO, 30, 1200)
        lcdlib.sleep_ms(970)
    lcdlib.print_line(1, "Fußgänger: ROT")
    lcdlib.clear_line(3)
    lcdlib.sleep_ms(1000)
    auto_ampel(1, 1, 0, "ROT-GELB")
    lcdlib.sleep_ms(1000)
