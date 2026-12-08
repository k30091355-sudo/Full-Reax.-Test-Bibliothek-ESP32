# lcdlib/core/i2c.py
# I²C-Bus erstellen und nach Geräten suchen.

from .errors import LCDError

# Bekannte Adressen, damit der Scanner hilfreiche Hinweise geben kann.
KNOWN = {
    0x20: "PCF8574 (LCD-Adapter, A0-A2 auf GND)",
    0x27: "PCF8574 (LCD-Adapter, Standard)",
    0x38: "PCF8574A (LCD-Adapter, A0-A2 auf GND)",
    0x3C: "OLED-Display (SSD1306/SH1106) – from lcdlib import oled",
    0x3D: "OLED-Display (zweite Adresse) – from lcdlib import oled",
    0x3F: "PCF8574A (LCD-Adapter, Standard)",
    0x48: "ADS1115 / Temperatursensor",
    0x51: "RTC PCF8563 (Uhrzeitmodul)",
    0x57: "EEPROM (z. B. auf RTC-Modul)",
    0x68: "RTC DS3231/DS1307 (Uhrzeitmodul) oder MPU6050",
    0x76: "BME280/BMP280",
    0x77: "BME280/BMP280/BMP180",
}

LCD_ADDRESSES = (0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27,
                 0x38, 0x39, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E, 0x3F)


OLED_LIKE = (0x3C, 0x3D)         # Adressen, unter denen meistens ein OLED antwortet


def hexaddr(a):
    return "0x{:02X}".format(a)


def create_i2c(sda=21, scl=22, freq=100000, bus=0):
    """I²C-Bus auf den angegebenen ESP32-Pins erstellen.
    Zuerst Hardware-I²C, falls das nicht geht Software-I²C."""
    try:
        from machine import I2C, Pin
    except ImportError:
        raise LCDError("Modul 'machine' fehlt. Läuft das Programm auf dem ESP32?")
    try:
        return I2C(bus, sda=Pin(sda), scl=Pin(scl), freq=freq)
    except Exception:
        pass
    try:
        from machine import SoftI2C
        return SoftI2C(sda=Pin(sda), scl=Pin(scl), freq=freq)
    except Exception as e:
        raise LCDError("I2C konnte nicht gestartet werden (SDA={}, SCL={}): {}\n"
                       "Pins prüfen – Standard: sda=21, scl=22.".format(sda, scl, e))


def scan(i2c):
    """Liste der gefundenen Adressen (ohne Ausgabe)."""
    try:
        return sorted(i2c.scan())
    except Exception:
        return []


def scan_i2c(i2c=None, sda=21, scl=22, freq=100000, show=True):
    """I²C-Geräte suchen und anzeigen. Gibt die Adressliste zurück.

    Beispiel:
        lcdlib.scan_i2c()            # Standardpins 21/22
        lcdlib.scan_i2c(sda=4, scl=5)
    """
    if i2c is None:
        i2c = create_i2c(sda, scl, freq)
    found = scan(i2c)
    if show:
        if not found:
            print("Keine I2C-Geräte gefunden.")
            print("Prüfe: SDA/SCL vertauscht? VCC und GND angeschlossen?")
        else:
            print("I2C-Geräte gefunden:")
            print("")
            for a in found:
                info = KNOWN.get(a)
                print(hexaddr(a) + ("   " + info if info else ""))
    return found


def find_lcd(i2c):
    """Erste Adresse, die nach einem LCD-Adapter aussieht, oder None.
    0x3C/0x3D sind meistens OLEDs: Sie werden nur genommen, wenn sonst nichts da ist."""
    found = [a for a in scan(i2c) if a in LCD_ADDRESSES]
    for a in found:
        if a not in OLED_LIKE:
            return a
    return found[0] if found else None
