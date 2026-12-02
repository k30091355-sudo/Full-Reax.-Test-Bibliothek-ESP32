# 07 – Formular: mehrere Eingaben nacheinander, mit <-- und --> verbunden
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

form = lcdlib.Form("ANMELDUNG", confirm=True)     # am Ende: SPEICHERN? JA/NEIN
form.add_text("NAME", max_length=12)
form.add_number("ALTER", min_value=1, max_value=99)
form.add_option("KLASSE", ["5A", "5B", "6A", "6B"])
form.add_yes_no("NEWSLETTER", default=False)
form.add_text("EMAIL", max_length=20, skip_if=lambda v: not v.get("NEWSLETTER"))

werte = form.run()            # dict oder None (abgebrochen)

lcdlib.clear()
if werte is None:
    lcdlib.print("ABGEBROCHEN")
else:
    lcdlib.print_at(0, 0, "NAME:  " + werte["NAME"])
    lcdlib.print_at(0, 1, "ALTER: {}".format(werte["ALTER"]))
    lcdlib.print_at(0, 2, "KLASSE: " + werte["KLASSE"])
