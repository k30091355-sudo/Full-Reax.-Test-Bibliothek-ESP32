# 29 – Piezo-Summer: Piepen ohne Verzögerung (kein LCD nötig)
#
# Piezo: + -> GPIO 4,  − -> GND
from lcdlib import piezo

PIEZO = 4

piezo.piep(PIEZO)                  # kurzer Piep
piezo.pause(500)
piezo.ton(PIEZO, 440, 300)         # 440 Hz, 300 ms
piezo.pause(500)
piezo.alarm(PIEZO, mal=3)          # dreimal schnell piepen
piezo.pause(500)
piezo.melodie(PIEZO, "C4 E4 G4 C5:2")

piezo.an(PIEZO)                    # Dauerton an – sofort
piezo.pause(1000)
piezo.aus(PIEZO)                   # und wieder aus
