# 19 – Ton ohne LCD: Piezo oder Lautsprecher an GPIO 4, kein Display nötig
#
# Verkabelung:
#   Piezo-Summer:  + -> GPIO 4,  − -> GND   (darf direkt)
#   Lautsprecher:  NIE direkt! Nur über Verstärker/Transistor (docs/HARDWARE.md)
from time import sleep
from lcdlib import tone, noTone

LAUTSPRECHER = 4

tone(LAUTSPRECHER, 440, 300)      # 440 Hz für 300 ms
sleep(0.2)
tone(LAUTSPRECHER, 660, 300)
sleep(0.2)

tone(LAUTSPRECHER, 880)           # Dauerton ...
sleep(1)
noTone(LAUTSPRECHER)              # ... und aus

# Kleine Melodie: (Frequenz, Dauer in ms)
melodie = [(523, 200), (659, 200), (784, 200), (1047, 400)]
for frequenz, dauer in melodie:
    tone(LAUTSPRECHER, frequenz, dauer)
    sleep(0.05)
