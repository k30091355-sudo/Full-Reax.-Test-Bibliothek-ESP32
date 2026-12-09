# 31 – Drehregler (Poti) lesen und in der Konsole anzeigen (kein LCD nötig)
#
# Poti: äußeres Bein -> 3V3, anderes äußeres Bein -> GND, Mitte -> GPIO 34
# Geht auch mit Lichtsensor (LDR + 10 kΩ) oder anderen Sensoren mit 0–3,3 V.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from time import sleep
from machine import ADC, Pin

poti = ADC(Pin(34))
poti.atten(ADC.ATTN_11DB)          # ganzer Bereich 0 – 3,3 V

while True:
    wert = poti.read_u16()         # 0 ... 65535
    prozent = wert * 100 // 65535
    print("Wert:", wert, "=", prozent, "%")
    sleep(0.5)
