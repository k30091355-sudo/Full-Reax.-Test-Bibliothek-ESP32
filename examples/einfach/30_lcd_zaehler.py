# 30 – Auf dem LCD von 0 bis 10 zählen
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)

lcdlib.print_center(0, "ICH ZÄHLE")
for zahl in range(11):
    lcdlib.print_center(2, str(zahl))
    lcdlib.sleep_ms(1000)

lcdlib.print_center(2, "Fertig!")
