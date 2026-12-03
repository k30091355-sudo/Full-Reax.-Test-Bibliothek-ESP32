# 18 – Uhrzeitmodul ganz einfach: Stunde, Minute, Sekunde stellen und lesen
#
# Modul (z. B. DS3231 mit den Pins + D C NC −) anschließen:
#   +  -> 3V3      D -> GPIO 21 (SDA)      C -> GPIO 22 (SCL)
#   −  -> GND      NC bleibt frei
from lcdlib import rtc

# Uhr EINMAL stellen: Zahlen anpassen, das # vorne entfernen, starten.
# Danach das # wieder davorsetzen – das Modul merkt sich die Zeit.
# rtc.seth(14)       # Stunde
# rtc.setm(30)       # Minute
# rtc.sets(0)        # Sekunde

h = rtc.geth()       # Stunde  in die Variable h
m = rtc.getm()       # Minute  in die Variable m
s = rtc.gets()       # Sekunde in die Variable s

print("Es ist", h, "Uhr", m, "und", s, "Sekunden.")

if h < 12:
    print("Guten Morgen!")
elif h < 18:
    print("Guten Tag!")
else:
    print("Guten Abend!")
