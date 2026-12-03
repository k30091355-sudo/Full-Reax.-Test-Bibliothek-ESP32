# 16 – Ton: Piep, eingebaute Töne, Melodie im Hintergrund, Tastenklicks
#
# Verkabelung (docs/HARDWARE.md, Abschnitt „Ton“):
#   A) einfacher Lautsprecher über Transistor oder PAM8403 (oder Piezo):
#        GPIO 4 -> Verstärker/Transistor -> Lautsprecher
#   B) I2S-Verstärker MAX98357A + normaler Lautsprecher (4–8 Ω):
#        BCLK -> GPIO 14, LRC -> GPIO 13, DIN -> GPIO 4, VIN -> 5V, GND -> GND
#
# NIE einen Lautsprecher direkt an einen GPIO anschließen!
import lcdlib
from lcdlib import sound

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

sound.init(pin=4, volume=7)                 # Variante A
# sound.init(bclk=14, lrc=13, din=4)        # Variante B (I2S-Verstärker)

sound.effect("start", wait=True)            # kleine Startmelodie
sound.feedback()                            # Klick bei jeder Taste, Ton bei Fehlern


def piep():
    sound.beep(1000, 150)


def tonleiter():
    sound.play("C4 D4 E4 F4 G4 A4 H4 C5:2", tempo=160)    # läuft im Hintergrund


def klingelton():
    # RTTTL-Klingelton (selbst geschrieben)
    sound.play("Hallo:d=8,o=5,b=140:c,e,g,c6,4p,g,c6,2e6")


def alle_effekte():
    for name in sound.effects():
        lcdlib.message(name, seconds=0.1)
        sound.effect(name, wait=True)
        lcdlib.sleep_ms(200)


def wav():
    # Nur mit I2S-Verstärker (Variante B) und WAV-Datei auf der SD-Karte
    if sound.kind() != "i2s":
        lcdlib.alert("WAV nur mit\nI2S-Verstaerker")
        return
    sound.play_wav("/sd/ding.wav")


menu = lcdlib.Menu("TON")
menu.add("PIEP", piep)
menu.add("TONLEITER", tonleiter)
menu.add("KLINGELTON", klingelton)
menu.add("ALLE EFFEKTE", alle_effekte)
menu.add_range("LAUTSTAERKE", sound.volume(), 0, 10, on_change=sound.volume)
menu.add("WAV ABSPIELEN", wav)
menu.add("STOPP", sound.stop)
menu.add("ENDE", lambda: lcdlib.EXIT)
menu.run()

sound.effect("aus", wait=True)
sound.deinit()
