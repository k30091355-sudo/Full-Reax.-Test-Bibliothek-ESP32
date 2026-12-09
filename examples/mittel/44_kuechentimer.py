# 44 – Küchentimer: Minuten und Sekunden einstellen, am Ende piept es
#
# Piezo an GPIO 4. Während der Timer läuft: OK = abbrechen.
import lcdlib
from lcdlib import piezo

PIEZO = 4

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

minuten = lcdlib.counter("MINUTEN", 3, 0, 99)
sekunden = lcdlib.counter("SEKUNDEN", 0, 0, 59, step=5)
gesamt = minuten * 60 + sekunden

if gesamt == 0:
    lcdlib.message("Keine Zeit eingestellt", seconds=2)
else:
    timer = lcdlib.Timer(countdown_s=gesamt)
    timer.start()
    lcdlib.clear()
    lcdlib.print_center(0, "KÜCHENTIMER")
    lcdlib.print_center(3, "OK = abbrechen")
    abgebrochen = False
    while not timer.finished():
        if lcdlib.button_pressed("ok"):
            abgebrochen = True
            break
        lcdlib.print_center(1, timer.text())
        rest_s = timer.remaining_ms() // 1000
        lcdlib.progress(gesamt - rest_s, gesamt, row=2, show_percent=False)
        lcdlib.sleep_ms(100)
    if abgebrochen:
        lcdlib.message("Abgebrochen", seconds=2)
    else:
        lcdlib.print_center(1, "FERTIG!")
        piezo.melodie(PIEZO, "C5 E5 G5 C6:2 P:4 C5 E5 G5 C6:2")
