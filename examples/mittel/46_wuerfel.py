# 46 – Würfel: OK drücken = würfeln (mit Klackern), das LCD zeigt die Augen
#
# Piezo an GPIO 4.  Stoppen: in Thonny auf den roten Stopp-Knopf.
from random import randint
import lcdlib
from lcdlib import piezo

PIEZO = 4

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

# Augen als drei Zeilen mit je drei Stellen ("o" = Punkt)
AUGEN = {1: ["   ", " o ", "   "], 2: ["o  ", "   ", "  o"],
         3: ["o  ", " o ", "  o"], 4: ["o o", "   ", "o o"],
         5: ["o o", " o ", "o o"], 6: ["o o", "o o", "o o"]}


def zeichnen(zahl):
    for zeile in range(3):
        lcdlib.print_at(2, zeile, "|" + AUGEN[zahl][zeile] + "|")
    lcdlib.print_at(10, 1, "= " + str(zahl) + " ")


lcdlib.clear()
lcdlib.print_line(3, "OK = würfeln")
zeichnen(6)
while True:
    lcdlib.wait_ok()
    for i in range(8):                  # kurz "rollen" lassen
        zeichnen(randint(1, 6))
        piezo.piep(PIEZO, 15, 1500)
        lcdlib.sleep_ms(40 + i * 15)
    zahl = randint(1, 6)
    zeichnen(zahl)
    if zahl == 6:
        piezo.melodie(PIEZO, "C5:8 E5:8 G5:4")
