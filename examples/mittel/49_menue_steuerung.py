# 49 – Menü steuert LED und Piezo: Schalter, Helligkeit, Testton
#
# LED an GPIO 16 (mit 220 Ω), Piezo an GPIO 4.
# Bedienung: ↑/↓ wählen, ←/→ ändern, OK = ausführen.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from machine import Pin, PWM
import lcdlib
from lcdlib import piezo

PIEZO = 4
led = PWM(Pin(16), freq=1000, duty_u16=0)

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)


def led_neu(_=None):
    """LED nach den Werten im Menü einstellen."""
    if menu.get_value("LED"):
        prozent = menu.get_value("Helligkeit")
        led.duty_u16(65535 * prozent // 100)
    else:
        led.duty_u16(0)


def testton():
    if menu.get_value("Ton"):
        piezo.ton(PIEZO, menu.get_value("Tonhöhe"), 300)


menu = lcdlib.Menu("STEUERUNG")
menu.add_toggle("LED", False, on_change=led_neu)
menu.add_range("Helligkeit", 50, 0, 100, step=10, unit="%", on_change=led_neu)
menu.add_toggle("Ton", True)
menu.add_range("Tonhöhe", 1000, 200, 4000, step=100, unit="Hz")
menu.add("Testton", testton)
menu.run()
