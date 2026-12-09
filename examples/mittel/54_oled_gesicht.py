# 54 – Gesicht auf dem OLED mit den Tasten steuern
#
#   ↑ = lachen   ↓ = weinen   ← = Augen kneifen   → = zwinkern   OK = Herz
# OLED an SDA 21 / SCL 22, Tasten wie immer (ein LCD ist nicht nötig).
# Stoppen: in Thonny auf den roten Stopp-Knopf.
import lcdlib
from lcdlib import oled

lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

ANIMATION = {"up": "lachen", "down": "weinen", "left": "kneifen",
             "right": "zwinkern", "ok": "herz"}

oled.emoji("glücklich")
while True:
    taste = lcdlib.wait_button()            # wartet auf irgendeine Taste
    oled.animation(ANIMATION[taste])
    oled.emoji("glücklich")
