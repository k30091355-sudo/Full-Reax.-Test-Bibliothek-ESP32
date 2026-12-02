# 05 – Buchstabentastatur: Namen eingeben
#   A-Z, Ä Ö Ü ß, -, ␣ (Leerzeichen), ⌫ (Löschen)
#   <-- = zurück/abbrechen   --> = fertig
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

name = lcdlib.input_text("NAME", max_length=10)

lcdlib.clear()
if name is None:
    lcdlib.print("ABGEBROCHEN")
else:
    lcdlib.print("HALLO " + name + "!")

# Fortgeschritten: Tastatur als Objekt
kb = lcdlib.Keyboard("STADT", max_length=12)
kb.set_value("BERL")              # Anfangstext
kb.set_cursor("I")                # Auswahl startet auf "I"
aktion, stadt = kb.run()          # ("next", "BERLIN") oder ("prev", ...)
lcdlib.print_at(0, 1, stadt)
