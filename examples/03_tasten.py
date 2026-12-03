# 03 – Die fünf Tasten direkt abfragen
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)   # gegen GND, interner Pull-up
lcdlib.set_debounce(30)
lcdlib.step_on_release(False)   # sofort beim Drücken reagieren (Standard: erst beim Loslassen)
lcdlib.set_repeat(delay_ms=450, rate_ms=120)   # Halten zählt weiter

wert = 0
lcdlib.print_at(0, 0, "HOCH/RUNTER: WERT")
lcdlib.print_at(0, 3, "OK lange = ENDE")
while True:
    if lcdlib.button_repeat("up"):          # auch beim Gedrückthalten
        wert += 1
    if lcdlib.button_repeat("down"):
        wert -= 1
    if lcdlib.button_pressed("left"):
        wert = 0
    if lcdlib.button_held("ok", 1500):      # 1,5 s gehalten
        break
    lcdlib.print_at(0, 1, "WERT: {:5d}".format(wert))
    lcdlib.sleep_ms(10)

lcdlib.clear()
lcdlib.print("ENDE")
