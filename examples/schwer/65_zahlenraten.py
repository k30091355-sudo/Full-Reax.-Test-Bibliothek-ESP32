# 65 – Zahlenraten: Der ESP32 denkt sich eine Zahl, du rätst. Mit Rekord je Stufe.
#
# Piezo an GPIO 4, Tasten wie immer.
from random import randint
import lcdlib
from lcdlib import piezo

PIEZO = 4
# Liste statt Dictionary: so bleibt die Reihenfolge im Menü auch auf dem ESP32 fest
STUFEN = [("Leicht (1-50)", 50), ("Mittel (1-100)", 100), ("Schwer (1-1000)", 1000)]

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)


def spielen():
    namen = [name for name, grenze in STUFEN]
    stufe = lcdlib.input_option("SCHWIERIGKEIT", namen)
    grenze = STUFEN[namen.index(stufe)][1]
    rekorde = lcdlib.Liste("Raten " + stufe.split()[0])     # z. B. "Raten Leicht"
    geheim = randint(1, grenze)
    versuche = 0
    while True:
        tipp = lcdlib.input_number("TIPP 1-{}".format(grenze), min_value=1, max_value=grenze,
                                   back=True)             # back=True: <-- zum Aufgeben
        if tipp is None:                                  # mit <-- abgebrochen
            if lcdlib.confirm("Aufgeben?", default=False):
                lcdlib.info("Die Zahl war\n{}".format(geheim), button="OK", center=True)
                return
            continue
        versuche = versuche + 1
        if tipp < geheim:
            piezo.ton(PIEZO, 400, 150)
            lcdlib.message("{}: zu klein!".format(tipp), seconds=1.5)
        elif tipp > geheim:
            piezo.ton(PIEZO, 1200, 150)
            lcdlib.message("{}: zu groß!".format(tipp), seconds=1.5)
        else:
            break
    piezo.melodie(PIEZO, "C5:8 E5:8 G5:8 C6:4")
    text = "Richtig! {}\n{} Versuche".format(geheim, versuche)
    if len(rekorde) == 0 or versuche < rekorde.min():
        rekorde.add(versuche)
        text = text + "\nNEUER REKORD!"
    else:
        text = text + "\nRekord: {}".format(rekorde.min())
    lcdlib.info(text, button="OK", center=True)


while True:
    spielen()
    if not lcdlib.confirm("Nochmal?", yes="Ja", no="Ende"):
        break

lcdlib.clear()
lcdlib.print_center(1, "Tschüss!")
