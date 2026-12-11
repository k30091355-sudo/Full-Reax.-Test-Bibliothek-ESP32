# Ton 1 – ein Piep
#
# Anschluss: Piezo-Summer  + an Pin 4,  − an GND
# (ein normaler Lautsprecher NUR über einen Verstärker, siehe docs/HARDWARE.md)
# Kein LCD nötig.
from lcdlib import tone

LAUTSPRECHER = 4                # an diesem Pin hängt der Summer

tone(LAUTSPRECHER, 1000, 500)   # 1000 Hz, 500 Millisekunden lang
