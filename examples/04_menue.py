# 04 – Auswahlmenü mit Untermenüs und eigenen Funktionen
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

licht = [True]


def licht_umschalten():
    licht[0] = not licht[0]
    lcdlib.backlight(licht[0])


def zeige_sensoren():
    # eigene, ganz normale LCD-Ausgabe
    lcdlib.clear()
    lcdlib.print_at(0, 0, "TEMPERATUR: 22.5°C")
    lcdlib.print_at(0, 1, "FEUCHTE:    48 %")
    lcdlib.print_at(0, 3, "OK = ZURÜCK")
    lcdlib.wait_ok()


def info():
    lcdlib.message("LCDLIB " + lcdlib.__version__, 2)


einstellungen = lcdlib.Menu("EINSTELLUNGEN")
einstellungen.add("LICHT", licht_umschalten, status=lambda: licht[0])
einstellungen.add("HELLIGKEIT", lambda: lcdlib.counter("HELLIGKEIT", 50, 0, 100, 5, "%"))
einstellungen.add("LAUTSTÄRKE", lambda: lcdlib.counter("LAUTSTÄRKE", 3, 0, 10))
# "ZURÜCK" wird in Untermenüs automatisch angehängt

spiele = lcdlib.Menu("SPIELE", mode="page")       # Seiten-Modus: ←/→ blättern
for i in range(1, 10):
    spiele.add("SPIEL {}".format(i), lambda n=i: lcdlib.message("SPIEL {}".format(n), 1))

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("EINSTELLUNGEN", einstellungen)
menu.add("SENSOREN", zeige_sensoren)
menu.add("SPIELE", spiele)
menu.add("INFO", info, symbol="heart")
menu.add("BEENDEN", lambda: lcdlib.EXIT)
menu.run()

lcdlib.print("TSCHÜSS!")
