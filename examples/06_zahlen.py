# 06 – Zahlentastatur (eigenes Raster: 0-9, ⌫, <-- -->)
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

alter = lcdlib.input_number("ALTER", min_value=1, max_value=99, max_length=2)
temp = lcdlib.input_number("SOLL-TEMP", min_value=-20, max_value=40, decimal=True)
pin = lcdlib.input_pin("PIN", length=4)        # als Text, z. B. "0815"

lcdlib.clear()
lcdlib.print_at(0, 0, "ALTER: {}".format(alter))
lcdlib.print_at(0, 1, "TEMP:  {}".format(temp))
lcdlib.print_at(0, 2, "PIN:   {}".format("OK" if pin else "-"))
if alter is not None:
    lcdlib.print_at(0, 3, "IN 10 JAHREN: {}".format(alter + 10))
