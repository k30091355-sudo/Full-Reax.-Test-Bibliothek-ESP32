# 14 – Umstieg von anderen LCD-Bibliotheken
#
# Vorhandener Code für python_lcd, LiquidCrystal_I2C (Arduino) oder RPLCD
# läuft mit lcdlib fast unverändert weiter. Nur der Import ändert sich.
# Danach stehen zusätzlich alle lcdlib-Funktionen (Menüs, Tastaturen ...)
# zur Verfügung.
from machine import I2C, Pin
import lcdlib

# ---------------------------------------------- 1) python_lcd (MicroPython)
# vorher:  from i2c_lcd import I2cLcd
from lcdlib.compat import I2cLcd

i2c = I2C(0, sda=Pin(21), scl=Pin(22), freq=100000)   # PCF8574: max. 100 kHz
lcd = I2cLcd(i2c, 0x27, 4, 20)            # Adresse, ZEILEN, SPALTEN
lcd.clear()
lcd.putstr("python_lcd-Stil\nÄÖÜ geht jetzt!")
lcdlib.sleep_ms(1500)

# ------------------------------------------------ 2) LiquidCrystal_I2C (Arduino)
from lcdlib.compat import LiquidCrystal_I2C

lcd = LiquidCrystal_I2C(0x27, 20, 4)      # Adresse, SPALTEN, ZEILEN
lcd.init()
lcd.backlight()
lcd.setCursor(0, 0)
lcd.print("Arduino-Stil")
lcd.setCursor(0, 1)
lcd.print(255, 16)                         # -> "FF"
lcdlib.sleep_ms(1500)

# --------------------------------------------------------- 3) RPLCD (Raspberry Pi)
from lcdlib.compat import CharLCD

lcd = CharLCD("PCF8574", 0x27, cols=20, rows=4)
lcd.clear()
lcd.write_string("RPLCD-Stil\r\n")
lcd.cursor_pos = (2, 0)                    # Achtung: (ZEILE, SPALTE)
lcd.write_string("Zeile 3")
lcdlib.sleep_ms(1500)

# ------------------------------------------------ und ab jetzt: alles von lcdlib
lcdlib.print_at(0, 3, "lcdlib: {:.1f}°C".format(21.5))
