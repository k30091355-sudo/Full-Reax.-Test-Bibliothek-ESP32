# lcdlib/sd/config.py
# Standard-Pins für SD-Kartenmodule am ESP32 (VSPI).
#
#   SD-Modul   ESP32
#   CS     ->  GPIO 5
#   SCK    ->  GPIO 18
#   MOSI   ->  GPIO 23
#   MISO   ->  GPIO 19
#   VCC    ->  5V (Module mit Spannungsregler) bzw. 3V3
#   GND    ->  GND
#
# Alle Pins sind frei wählbar: sd.init(sck=..., miso=..., mosi=..., cs=...)

DEFAULTS = {
    "sck": 18,
    "miso": 19,
    "mosi": 23,
    "cs": 5,
    "slot": 2,              # SPI-Slot von machine.SDCard (2 = VSPI)
    "freq": 10000000,       # 10 MHz; bei Problemen kleiner wählen (z. B. 1000000)
    "mount": "/sd",
    "csv_delimiter": ";",   # passt zu deutschem Excel
    "csv_decimal": ",",
}

CHUNK = 512                 # Lesepuffer: große Dateien werden stückweise gelesen
