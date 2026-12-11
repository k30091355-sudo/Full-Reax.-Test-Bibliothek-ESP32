# 56 – 10 Messwerte sammeln, speichern und auswerten
#
# Poti oder Sensor an GPIO 34 (0 – 3,3 V). Die Werte landen in der Liste
# "Messung" (bleibt gespeichert, kann an Excel gesendet werden).
from machine import ADC, Pin
import lcdlib

sensor = ADC(Pin(34))
sensor.atten(ADC.ATTN_11DB)

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

messung = lcdlib.Liste("Messung")
messung.clear()                                 # jedes Mal neu anfangen

balken = lcdlib.Progress("MESSE ...", 10)
for nr in range(10):
    wert = sensor.read_u16() * 100 // 65535     # 0 ... 100 %
    messung.add(wert)
    balken.update(nr + 1)
    lcdlib.sleep_ms(1000)

lcdlib.status([("Kleinster", messung.min()),
               ("Größter", messung.max()),
               ("Mittel", round(messung.average(), 1))], title="ERGEBNIS")
lcdlib.wait_ok()
