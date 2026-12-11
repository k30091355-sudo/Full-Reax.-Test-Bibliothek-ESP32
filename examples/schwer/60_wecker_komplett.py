# 60 – Wecker komplett: Uhr, Einstellungsmenü, Schlummern, Weckzeit bleibt gespeichert
#
# LCD + Uhrzeitmodul an SDA 21 / SCL 22, Piezo an GPIO 4, Tasten wie immer.
#   Uhr-Anzeige:  OK = Einstellungen
#   Beim Wecken:  OK = aus,  ↓ = 5 Minuten schlummern
# Stoppen: in Thonny auf den roten Stopp-Knopf.
import lcdlib
from lcdlib import rtc, piezo

PIEZO = 4
SCHLUMMERN = 5                         # Minuten

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

# Gespeicherte Einstellungen laden: [an (1/0), Stunde, Minute]
speicher = lcdlib.Liste("Wecker")
werte = speicher.values()
if len(werte) == 3:
    an, stunde, minute = werte[0] == 1, werte[1], werte[2]
else:
    an, stunde, minute = False, 7, 0   # noch nie gespeichert

menu = lcdlib.Menu("EINSTELLUNGEN")
menu.add_toggle("Wecker", an)
menu.add_range("Stunde", stunde, 0, 23, wrap=True)
menu.add_range("Minute", minute, 0, 59, step=5, wrap=True)
menu.add_list("Ton", ["Piepen", "Melodie"])
menu.add("Uhr stellen", rtc.set_with_buttons)
menu.add("Fertig", lambda: lcdlib.EXIT)


def speichern():
    speicher.clear()
    speicher.add(1 if menu.get_value("Wecker") else 0)
    speicher.add(menu.get_value("Stunde"))
    speicher.add(menu.get_value("Minute"))


def weckzeit():
    return "{:02d}:{:02d}".format(menu.get_value("Stunde"), menu.get_value("Minute"))


def plus_minuten(minuten):
    """Uhrzeit in `minuten` Minuten als Text, z. B. "07:05"."""
    gesamt = rtc.geth() * 60 + rtc.getm() + minuten
    return "{:02d}:{:02d}".format(gesamt // 60 % 24, gesamt % 60)


def klingeln():
    """Weckt, bis OK oder ↓ gedrückt wird. True = schlummern."""
    lcdlib.clear()
    lcdlib.print_center(0, "AUFSTEHEN!")
    lcdlib.print_center(1, rtc.time_str(seconds=False))
    lcdlib.print_line(3, "OK=aus ↓=schlummern")
    while True:
        if menu.get_value("Ton") == "Melodie":
            piezo.melodie(PIEZO, "C5:16 E5:16 G5:16 C6:8")
        else:
            piezo.alarm(PIEZO, mal=2)
        for _ in range(10):            # eine Sekunde lang auf die Tasten achten
            if lcdlib.button_pressed("ok"):
                return False
            if lcdlib.button_pressed("down"):
                return True
            lcdlib.sleep_ms(100)


schlummer_bis = None                   # z. B. "07:05" nach dem Schlummern
schon_geklingelt = ""                  # in dieser Minute nicht noch einmal
lcdlib.clear()
while True:
    jetzt = rtc.time_str(seconds=False)
    ziel = schlummer_bis or weckzeit()
    lcdlib.print_center(0, rtc.weekday_name() + " " + rtc.date_str()[:6])
    lcdlib.print_center(1, rtc.time_str())
    if not menu.get_value("Wecker"):
        lcdlib.print_center(2, "Wecker aus")
    elif schlummer_bis:
        lcdlib.print_center(2, "Schlummern bis " + ziel)
    else:
        lcdlib.print_center(2, "Wecker " + ziel)
    lcdlib.print_line(3, "OK = Einstellungen")

    if menu.get_value("Wecker") and jetzt == ziel and jetzt != schon_geklingelt:
        schon_geklingelt = jetzt
        if klingeln():
            schlummer_bis = plus_minuten(SCHLUMMERN)
        else:
            schlummer_bis = None
        piezo.aus(PIEZO)
        lcdlib.clear()

    if lcdlib.button_pressed("ok"):
        menu.run()
        speichern()
        schlummer_bis = None
        lcdlib.clear()
    lcdlib.sleep_ms(100)
