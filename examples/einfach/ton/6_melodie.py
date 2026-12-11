# Ton 6 – Melodie: Alle meine Entchen
#
# Jeder Ton hat eine Frequenz und eine Länge in Millisekunden.
from time import sleep
from lcdlib import tone

LAUTSPRECHER = 4

C = 262
D = 294
E = 330
F = 349
G = 392
A = 440

KURZ = 300
LANG = 600

melodie = [
    (C, KURZ), (D, KURZ), (E, KURZ), (F, KURZ), (G, LANG), (G, LANG),
    (A, KURZ), (A, KURZ), (A, KURZ), (A, KURZ), (G, LANG),
    (A, KURZ), (A, KURZ), (A, KURZ), (A, KURZ), (G, LANG),
    (F, KURZ), (F, KURZ), (F, KURZ), (F, KURZ), (E, LANG), (E, LANG),
    (D, KURZ), (D, KURZ), (D, KURZ), (D, KURZ), (C, LANG),
]

for ton, laenge in melodie:
    tone(LAUTSPRECHER, ton, laenge)
    sleep(0.05)                     # winzige Pause, damit man die Töne trennt
