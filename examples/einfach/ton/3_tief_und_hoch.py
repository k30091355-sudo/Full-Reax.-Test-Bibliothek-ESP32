# Ton 3 – tiefer und hoher Ton
#
# Kleine Zahl = tiefer Ton, große Zahl = hoher Ton
from time import sleep
from lcdlib import tone

LAUTSPRECHER = 4

tone(LAUTSPRECHER, 200, 500)    # tief
sleep(0.3)                      # kurze Pause
tone(LAUTSPRECHER, 2000, 500)   # hoch
