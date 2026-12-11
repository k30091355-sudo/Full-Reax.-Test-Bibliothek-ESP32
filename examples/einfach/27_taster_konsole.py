# 27 – Taster abfragen und in der Konsole anzeigen (kein LCD nötig)
#
# Taster: ein Bein an GPIO 27, das andere an GND.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from time import sleep
from machine import Pin

taster = Pin(27, Pin.IN, Pin.PULL_UP)     # gedrückt = 0, losgelassen = 1
zaehler = 0
vorher = 1

while True:
    jetzt = taster.value()
    if vorher == 1 and jetzt == 0:          # gerade eben gedrückt
        zaehler = zaehler + 1
        print("Gedrückt! Schon", zaehler, "mal.")
    vorher = jetzt
    sleep(0.02)                             # 20 ms warten = Taster prellt nicht
