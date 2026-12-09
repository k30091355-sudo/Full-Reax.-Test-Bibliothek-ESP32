# 63 – Kleines Haustier: das OLED zeigt das Gesicht, das LCD die Werte
#
#   ↑ = füttern   → = spielen   ↓ = schlafen legen
# Alle 3 Sekunden wird es etwas hungriger, langweiliger und müder.
# LCD + OLED an SDA 21 / SCL 22, Piezo an GPIO 4, Tasten wie immer.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from time import ticks_ms, ticks_diff
import lcdlib
from lcdlib import oled, piezo

PIEZO = 4

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

satt = 80
laune = 80
energie = 80


def begrenzen(wert):
    return max(0, min(100, wert))


def zeile(y, name, wert):
    balken = "#" * (wert // 10) + "." * (10 - wert // 10)
    lcdlib.print_at(0, y, "{:<6}{}{:4d}".format(name, balken, wert))


def gesicht():
    if satt == 0 or laune == 0 or energie == 0:
        return "weinen"
    if satt < 30 or laune < 30:
        return "traurig"
    if energie < 30:
        return "schlafen"
    if satt > 70 and laune > 70:
        return "lachen"
    return "glücklich"


lcdlib.print_line(3, "↑Essen →Spiel ↓Bett")
altes_gesicht = None
letzte_runde = ticks_ms()

while True:
    if lcdlib.button_pressed("up"):
        satt = begrenzen(satt + 30)
        piezo.melodie(PIEZO, "C5:16 E5:16")
        oled.huepfen("zunge", mal=2)
        altes_gesicht = None                     # Gesicht neu zeichnen
    if lcdlib.button_pressed("right"):
        laune = begrenzen(laune + 25)
        energie = begrenzen(energie - 10)
        piezo.melodie(PIEZO, "G5:16 E5:16 G5:16")
        oled.animation("lachen")
        altes_gesicht = None
    if lcdlib.button_pressed("down"):
        oled.animation("schlafen")
        energie = 100
        altes_gesicht = None

    if ticks_diff(ticks_ms(), letzte_runde) >= 3000:   # die Zeit vergeht ...
        letzte_runde = ticks_ms()
        satt = begrenzen(satt - 5)
        laune = begrenzen(laune - 3)
        energie = begrenzen(energie - 2)

    zeile(0, "Satt", satt)
    zeile(1, "Laune", laune)
    zeile(2, "Kraft", energie)

    neu = gesicht()
    if neu != altes_gesicht:                     # nur bei einer Änderung zeichnen
        if neu == "weinen":
            piezo.ton(PIEZO, 300, 500)
            oled.animation("weinen")
        oled.emoji(neu)
        altes_gesicht = neu
    lcdlib.sleep_ms(50)
