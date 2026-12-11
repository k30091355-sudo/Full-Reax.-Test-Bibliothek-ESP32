# Ton 7 – Klingel: Taster gedrückt = Ton, losgelassen = Ruhe
#
# Anschluss Taster: ein Bein an Pin 27, das andere an GND
# Stoppen: in Thonny auf den roten Stopp-Knopf
from machine import Pin
from time import sleep
from lcdlib import tone, noTone

LAUTSPRECHER = 4
taster = Pin(27, Pin.IN, Pin.PULL_UP)   # gedrückt = 0, losgelassen = 1

while True:
    if taster.value() == 0:
        tone(LAUTSPRECHER, 1000)        # Ton an
    else:
        noTone(LAUTSPRECHER)            # Ton aus
    sleep(0.01)
