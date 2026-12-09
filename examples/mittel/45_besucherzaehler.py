# 45 – Besucherzähler: OK = +1 Besucher (wird mit Uhrzeit gespeichert)
#
# Die Liste bleibt nach dem Ausschalten erhalten und kann an Excel
# gesendet werden (lcdlib.send_lists(), siehe docs/BEFEHLE.md).
# ← lange halten (2 s) = Zähler löschen.  Piezo an GPIO 4.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
import lcdlib
from lcdlib import rtc, piezo

PIEZO = 4

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

besucher = lcdlib.Liste("Besucher")      # gibt es die Liste schon, geht sie weiter


def anzeigen():
    lcdlib.clear()
    lcdlib.print_center(0, "BESUCHER")
    lcdlib.print_center(1, str(len(besucher)))
    if len(besucher) > 0:
        lcdlib.print_center(2, "Letzter: " + str(besucher[-1]))
    lcdlib.print_line(3, "OK=+1   ← halten=0")


anzeigen()
while True:
    if lcdlib.button_pressed("ok"):
        besucher.add(rtc.time_str())     # Uhrzeit des Besuchers speichern
        piezo.piep(PIEZO, 50)
        anzeigen()
    if lcdlib.button_held("left", 2000):
        if lcdlib.confirm("Wirklich löschen?", default=False):
            besucher.clear()
        anzeigen()
    lcdlib.sleep_ms(10)
