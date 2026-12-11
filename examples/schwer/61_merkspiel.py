# 61 – Merkspiel: Pfeile und Töne merken und in der gleichen Reihenfolge drücken
#
# Jede Runde kommt ein Schritt dazu. Falsch oder länger als 5 s gewartet = vorbei.
# Der Rekord bleibt gespeichert.  Piezo an GPIO 4, Tasten wie immer.
from random import choice
import lcdlib
from lcdlib import piezo

PIEZO = 4
TASTEN = ["up", "down", "left", "right"]
NAME = {"up": "HOCH", "down": "RUNTER", "left": "LINKS", "right": "RECHTS"}
TON = {"up": 523, "down": 659, "left": 784, "right": 988}

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

rekorde = lcdlib.Liste("Merkspiel-Rekord")
rekord = rekorde.max() if len(rekorde) > 0 else 0


def zeigen(taste):
    lcdlib.print_center(2, NAME[taste])
    piezo.ton(PIEZO, TON[taste], 350)
    lcdlib.clear_line(2)
    lcdlib.sleep_ms(150)


def runde(folge):
    """Folge vorspielen und nachdrücken lassen. True = alles richtig."""
    lcdlib.clear()
    lcdlib.print_center(0, "RUNDE {}".format(len(folge)))
    lcdlib.print_center(3, "Gut aufpassen ...")
    lcdlib.sleep_ms(800)
    for taste in folge:
        zeigen(taste)
    lcdlib.print_center(3, "Jetzt du!")
    for richtig in folge:
        taste = lcdlib.wait_button(TASTEN, 5000)      # None = zu langsam
        if taste != richtig:
            return False
        zeigen(taste)
    return True


while True:
    lcdlib.info("Merk dir die Reihenfolge!\nRekord: {} Runden".format(rekord), button="START")
    folge = []
    while True:
        folge.append(choice(TASTEN))
        if not runde(folge):
            break
        lcdlib.sleep_ms(500)
    geschafft = len(folge) - 1
    piezo.melodie(PIEZO, "G4:8 E4:8 C4:2")
    if geschafft > rekord:
        rekord = geschafft
        rekorde.add(geschafft)
        lcdlib.message("NEUER REKORD!\n{} Runden".format(geschafft), seconds=3)
    else:
        lcdlib.message("Vorbei!\n{} Runden".format(geschafft), seconds=3)
