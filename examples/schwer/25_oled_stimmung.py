# 25 – Reaktionstest mit LCD-Menü und zwei OLEDs als "Gesicht"
#
# Das LCD zeigt das Menü, die beiden OLEDs nebeneinander ein großes Emoji:
#   schnell -> lachen,  mittel -> glücklich,  langsam -> traurig,  zu früh -> wütend
# Bei einer neuen Bestzeit läuft ein Lauftext mit Pokal über beide OLEDs.
#
# LCD und OLEDs hängen am selben Bus (SDA 21, SCL 22). Tasten wie immer.
from time import ticks_ms, ticks_diff, sleep_ms
from random import randint
import lcdlib
from lcdlib import oled

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

bestzeit = None


def gesicht(zeit):
    if zeit is None:
        return "wütend"
    if zeit < 250:
        return "lachen"
    if zeit < 400:
        return "glücklich"
    return "traurig"


def Versuch():
    global bestzeit
    oled.emoji("mittel")
    lcdlib.clear()
    lcdlib.print_center(1, "Warte ...")
    # wait_button wartet höchstens so lange; kommt OK schon vorher -> zu früh
    if lcdlib.wait_button(("ok",), randint(1500, 4000)):
        zeit = None
        lcdlib.print_center(1, "Zu früh!")
    else:
        oled.emoji("überrascht")
        lcdlib.print_center(1, "JETZT!")
        start = ticks_ms()
        lcdlib.wait_ok()
        zeit = ticks_diff(ticks_ms(), start)
        lcdlib.print_center(1, "{} ms".format(zeit))
    oled.emoji(gesicht(zeit))
    sleep_ms(1500)
    if zeit is not None and (bestzeit is None or zeit < bestzeit):
        bestzeit = zeit
        oled.clear()
        # Achtung: bei .format() Emojis mit doppelten Klammern schreiben: {{pokal}}
        oled.scroll_text("Neue Bestzeit {{pokal}} {} ms".format(zeit), size=3, step=4)
        oled.emoji("pokal")


def Bestzeit():
    if bestzeit is None:
        lcdlib.message("Noch keine Zeit", seconds=2)
    else:
        oled.emoji("krone")
        lcdlib.message("Bestzeit: {} ms".format(bestzeit), seconds=2)


menu = lcdlib.Menu("Reaktionstest")
menu.add("Start", Versuch)
menu.add("Bestzeit", Bestzeit)
menu.add("Beenden", lambda: lcdlib.EXIT)
oled.emoji("glücklich")
menu.run()
oled.clear()
oled.emoji("schlafen")
lcdlib.print("Tschüss!")
