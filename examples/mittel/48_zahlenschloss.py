# 48 – Zahlenschloss: richtige PIN = LED an (Tür offen), 3x falsch = Sperre
#
# LED (oder Relais/Servo) an GPIO 16, Piezo an GPIO 4.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from machine import Pin
import lcdlib
from lcdlib import piezo

GEHEIM = "1234"        # eigene PIN hier eintragen
PIEZO = 4
schloss = Pin(16, Pin.OUT)
schloss.off()

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

fehlversuche = 0
while True:
    pin = lcdlib.input_pin("PIN EINGEBEN", length=4)
    if pin is None:                       # mit <-- abgebrochen
        continue
    if pin == GEHEIM:
        fehlversuche = 0
        schloss.on()
        piezo.melodie(PIEZO, "C5:8 E5:8 G5:4")
        lcdlib.message("Offen!", seconds=3)
        schloss.off()
    else:
        fehlversuche = fehlversuche + 1
        piezo.ton(PIEZO, 200, 500)
        lcdlib.error("Falsche PIN ({}/3)".format(fehlversuche), seconds=2)
        if fehlversuche >= 3:
            for rest in range(10, 0, -1):     # 10 Sekunden gesperrt
                lcdlib.clear()
                lcdlib.print_center(1, "GESPERRT")
                lcdlib.print_center(2, "noch {} s".format(rest))
                lcdlib.sleep_ms(1000)
            fehlversuche = 0
