# 00 – I²C-Scanner: Welche Adresse hat mein LCD?
# Ausgabe im REPL, z. B.:
#   I2C-Geräte gefunden:
#   0x27   PCF8574 (LCD-Adapter, Standard)
import lcdlib

lcdlib.scan_i2c(sda=21, scl=22)
