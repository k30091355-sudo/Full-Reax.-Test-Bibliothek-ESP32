# 21 – Kleiner Reaktionstest mit LED, Frühstart-Erkennung und Bestzeit
#
# LED:  GPIO 16 -> 220 Ω -> LED + (langes Bein),  LED − -> GND
# Taste: OK (GPIO 27) gegen GND
from time import ticks_ms, ticks_diff, sleep_ms
from random import randint
from machine import Pin
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
OK = Pin(27, Pin.IN, Pin.PULL_UP)       # gedrückt = 0
LED = Pin(16, Pin.OUT)

bestzeit = None


def warten(ms):
    """Wartet ms Millisekunden. True = Frühstart (Taste zu früh gedrückt)."""
    start = ticks_ms()
    while ticks_diff(ticks_ms(), start) < ms:
        if OK.value() == 0:
            return True
        sleep_ms(5)
    return False


def ein_versuch():
    while OK.value() == 0:              # erst loslassen
        sleep_ms(5)
    lcdlib.clear()
    lcdlib.print_center(1, "Warte...")
    if warten(randint(2000, 5000)):
        lcdlib.message("Zu früh!", seconds=2)
        return None
    LED.on()
    lcdlib.print_center(1, "JETZT!")
    start = ticks_ms()
    while OK.value() == 1:              # warten, bis gedrückt
        sleep_ms(1)
    LED.off()
    return ticks_diff(ticks_ms(), start)


while True:
    lcdlib.info("Drücke OK, sobald die LED leuchtet!", button="Start")
    zeit = ein_versuch()
    if zeit is not None:
        if bestzeit is None or zeit < bestzeit:
            bestzeit = zeit
        lcdlib.clear()
        lcdlib.print_line(0, "Zeit:     {} ms".format(zeit))
        lcdlib.print_line(1, "Bestzeit: {} ms".format(bestzeit))
        sleep_ms(2500)
    if not lcdlib.confirm("Nochmal?", yes="Ja", no="Ende"):
        break

lcdlib.clear()
lcdlib.print_center(1, "Tschüss!")
