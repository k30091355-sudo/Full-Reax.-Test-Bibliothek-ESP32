# 01 – Der erste Test: LCD funktioniert?
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.print_at(0, 0, "LCD FUNKTIONIERT")
lcdlib.print_at(0, 1, "Grüße aus München!")    # Umlaute gehen auch
