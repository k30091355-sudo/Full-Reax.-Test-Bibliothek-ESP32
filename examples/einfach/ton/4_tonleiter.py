# Ton 4 – Tonleiter C D E F G A H C
#
# Die Töne stehen in einer Liste, die Schleife spielt einen nach dem anderen.
from lcdlib import tone

LAUTSPRECHER = 4

toene = [262, 294, 330, 349, 392, 440, 494, 523]

for ton in toene:
    tone(LAUTSPRECHER, ton, 300)
