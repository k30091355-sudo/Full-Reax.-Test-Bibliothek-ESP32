# 58 – Jukebox: Lied im Menü auswählen, es läuft im Hintergrund
#
# Lautsprecher (über Transistor/PAM8403) oder Piezo an GPIO 4.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
import lcdlib
from lcdlib import sound

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
sound.init(pin=4, volume=7)

# (Name, Noten) – eine Liste, damit die Reihenfolge im Menü fest bleibt
# (bei einem Dictionary {…} ist sie auf dem ESP32 durcheinander)
LIEDER = [
    ("Tonleiter", "C4 D4 E4 F4 G4 A4 H4 C5:2"),
    ("Alle meine Entchen", "C4:8 D4:8 E4:8 F4:8 G4 G4 A4:8 A4:8 A4:8 A4:8 G4:2"),
    ("Fanfare", "G4:8 C5:8 E5:8 G5:4. E5:8 G5:2"),
    ("Sirene", "880:4 660:4 880:4 660:4 880:4 660:4"),
]


def abspielen(noten):
    """Macht für jedes Lied eine eigene kleine Funktion für das Menü."""
    def spielen():
        sound.play(noten)                       # läuft im Hintergrund weiter
    return spielen


menu = lcdlib.Menu("JUKEBOX")
for name, noten in LIEDER:
    menu.add(name, abspielen(noten))
menu.add("Stopp", sound.stop)
menu.run()
