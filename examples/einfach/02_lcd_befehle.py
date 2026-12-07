# 02 – Normale LCD-Programmierung (wie LiquidCrystal_I2C)
import time
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)

lcdlib.clear()
lcdlib.print("Hallo Welt!")
lcdlib.set_cursor(0, 1)              # x = Spalte, y = Zeile
lcdlib.print("ESP32 funktioniert")

lcdlib.print_number(3.14159, 2, x=0, y=2)     # "3.14"
lcdlib.print_right(2, "RECHTS")
lcdlib.print_center(3, "MITTE")
time.sleep(2)

# Cursor
lcdlib.set_cursor(5, 0)
lcdlib.cursor_on()
lcdlib.cursor_blink(True)
time.sleep(2)
lcdlib.cursor_off()

# Beleuchtung und Display
lcdlib.backlight_off()
time.sleep(1)
lcdlib.backlight_on()
lcdlib.display_off()
time.sleep(1)
lcdlib.display_on()

# Display verschieben
for _ in range(4):
    lcdlib.scroll_left()
    time.sleep(0.3)
for _ in range(4):
    lcdlib.scroll_right()
    time.sleep(0.3)

# Variable laufend anzeigen – nur geänderte Zeichen werden gesendet
lcdlib.clear()
for i in range(101):
    lcdlib.print_at(0, 0, "ZAEHLER: {:3d}".format(i))
    time.sleep(0.05)

# zu langer Text: abschneiden (Standard), umbrechen oder Fehler
lcdlib.config(overflow="wrap")
lcdlib.clear()
lcdlib.print("Dieser Text ist zu lang fuer eine Zeile und wird umgebrochen")
