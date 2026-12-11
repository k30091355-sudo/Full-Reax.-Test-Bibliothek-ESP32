# 47 – Quiz: Fragen mit Antworten zum Auswählen, am Ende die Punkte
#
# Eigene Fragen einfach in die Liste FRAGEN schreiben.  Piezo an GPIO 4.
import lcdlib
from lcdlib import piezo

PIEZO = 4

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

# (Frage, [Antworten], richtige Antwort)
FRAGEN = [
    ("3 + 4 = ?", ["6", "7", "8"], "7"),
    ("Hauptstadt?", ["Berlin", "Bonn", "Hamburg"], "Berlin"),
    ("Beine Spinne?", ["6", "8", "10"], "8"),
    ("Wasser kocht bei", ["50 °C", "100 °C", "150 °C"], "100 °C"),
]

punkte = 0
for frage, antworten, richtig in FRAGEN:
    wahl = lcdlib.input_option(frage, antworten)
    if wahl == richtig:
        punkte = punkte + 1
        piezo.melodie(PIEZO, "C5:8 G5:8")
        lcdlib.message("Richtig!", seconds=1)
    else:
        piezo.ton(PIEZO, 200, 400)
        lcdlib.message("Falsch! Richtig:\n" + richtig, seconds=2)

lcdlib.info("Du hast {} von {}\nPunkten!".format(punkte, len(FRAGEN)), button="ENDE",
            center=True)
