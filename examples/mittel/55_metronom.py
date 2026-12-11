# 55 – Metronom: ↑/↓ = schneller/langsamer, OK = Start/Stopp
#
# Piezo an GPIO 4. Der erste Schlag im Takt klingt höher.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from time import ticks_ms, ticks_diff
import lcdlib
from lcdlib import piezo

PIEZO = 4

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
lcdlib.step_on_release(False)                  # Halten = schnell verstellen
lcdlib.set_repeat(delay_ms=400, rate_ms=80)

tempo = 100                                     # Schläge pro Minute
laeuft = False
schlag = 0
letzter = ticks_ms()
lcdlib.print_center(0, "METRONOM")
lcdlib.print_line(3, "↑↓ Tempo  OK Start")

while True:
    if lcdlib.button_repeat("up"):
        tempo = min(240, tempo + 1)
    if lcdlib.button_repeat("down"):
        tempo = max(30, tempo - 1)
    if lcdlib.button_pressed("ok"):
        laeuft = not laeuft
        schlag = 0
        letzter = ticks_ms()
    lcdlib.print_center(1, "{} pro Minute".format(tempo))
    if laeuft and ticks_diff(ticks_ms(), letzter) >= 60000 // tempo:
        letzter = ticks_ms()
        schlag = schlag % 4 + 1
        piezo.an(PIEZO, 2000 if schlag == 1 else 1000)
        lcdlib.print_center(2, "* " * schlag)
        lcdlib.sleep_ms(30)
        piezo.aus(PIEZO)
    if not laeuft:
        lcdlib.print_center(2, "gestoppt")
    lcdlib.sleep_ms(5)
