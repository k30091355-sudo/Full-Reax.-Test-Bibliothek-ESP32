# Ton 2 – Ton an, warten, Ton aus
#
# tone(pin, frequenz)  -> Ton bleibt an ...
# noTone(pin)          -> ... bis er ausgeschaltet wird
from time import sleep
from lcdlib import tone, noTone

LAUTSPRECHER = 4

tone(LAUTSPRECHER, 440)     # Ton an (440 Hz)
sleep(2)                    # 2 Sekunden warten
noTone(LAUTSPRECHER)        # Ton aus
