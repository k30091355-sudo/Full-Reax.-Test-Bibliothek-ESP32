# 08 – Seiten, Navigation und eigene Tastenfunktionen
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

zaehler = [0]


def zeichne_start(lcd):
    lcdlib.print_at(0, 1, "ZÄHLER: {}".format(zaehler[0]))
    lcdlib.print_at(0, 3, "↑↓ ZÄHLEN  → WEITER")


start = lcdlib.Page("STARTSEITE", draw=zeichne_start)
start.on("up", lambda: zaehler.__setitem__(0, zaehler[0] + 1))
start.on("down", lambda: zaehler.__setitem__(0, zaehler[0] - 1))
start.on("right", lcdlib.next_page)

uhr = lcdlib.Page("UHR", refresh_ms=500)
timer = lcdlib.Timer()
timer.start()
uhr.add_text(0, 1, lambda: "LAUFZEIT " + timer.text())
uhr.add_text(0, 3, "← ZURÜCK  → WEITER")
uhr.on("left", lcdlib.previous_page)
uhr.on("right", lcdlib.next_page)

ende = lcdlib.Page("ENDE", lines=["OK = PROGRAMM ENDE", "", "← ZURÜCK"])
ende.on("left", lcdlib.previous_page)
ende.on("ok", lambda: lcdlib.EXIT)

lcdlib.set_pages([start, uhr, ende])
lcdlib.open_page(start)       # läuft, bis auf der letzten Seite OK gedrückt wird

lcdlib.print("FERTIG")
