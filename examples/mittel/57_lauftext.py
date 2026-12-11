# 57 – Eigenen Text eintippen und als Lauftext anzeigen
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

while True:
    text = lcdlib.input_text("DEIN TEXT", max_length=40, min_length=1)
    if text is None:                         # mit <-- abgebrochen
        break
    lcdlib.clear()
    lcdlib.print_center(0, "LAUFTEXT")
    lcdlib.scroll_text(text, row=2, loops=2)
    if not lcdlib.confirm("Neuer Text?", yes="Ja", no="Ende"):
        break

lcdlib.clear()
lcdlib.print_center(1, "Tschüss!")
