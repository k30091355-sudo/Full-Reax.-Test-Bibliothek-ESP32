# lcdlib/rtc/chips.py
# Treiber für die üblichen Uhrzeitmodule (RTC = Real Time Clock) am I²C-Bus:
#
#   DS3231   0x68   sehr genau (±2 ppm ≈ 1 Minute pro Jahr), Temperatursensor
#   DS1307   0x68   einfach, ungenauer (einige Sekunden pro Tag)
#   PCF8563  0x51   sparsam, z. B. auf vielen fertigen ESP32-Boards
#
# Alle Module speichern die Zeit als BCD-Zahlen (jede Ziffer 4 Bit) und
# laufen mit ihrer Knopfzelle weiter, wenn der ESP32 aus ist.

ADDR_DS = 0x68
ADDR_PCF = 0x51


def bcd2dec(b):
    return (b >> 4) * 10 + (b & 0x0F)


def dec2bcd(n):
    return ((n // 10) << 4) | (n % 10)


class _Chip:
    name = "?"
    address = ADDR_DS
    has_temperature = False

    def __init__(self, i2c, address=None):
        self.i2c = i2c
        if address is not None:
            self.address = address

    def _read(self, reg, n):
        return self.i2c.readfrom_mem(self.address, reg, n)

    def _write(self, reg, data):
        self.i2c.writeto_mem(self.address, reg, bytes(data))

    def temperature(self):
        return None


class DS1307(_Chip):
    name = "DS1307"

    def read(self):
        b = self._read(0x00, 7)
        return (2000 + bcd2dec(b[6]), bcd2dec(b[5] & 0x1F), bcd2dec(b[4] & 0x3F),
                _hour(b[2]), bcd2dec(b[1] & 0x7F), bcd2dec(b[0] & 0x7F))

    def write(self, t, wd):
        y, m, d, h, mi, s = t[:6]
        # Bit 7 der Sekunden = 0: Uhr läuft. Stunde im 24-Stunden-Format.
        self._write(0x00, (dec2bcd(s), dec2bcd(mi), dec2bcd(h), wd + 1,
                           dec2bcd(d), dec2bcd(m), dec2bcd(y - 2000)))

    def lost_power(self):
        """True, wenn die Uhr angehalten ist (neu oder Knopfzelle leer)."""
        return bool(self._read(0x00, 1)[0] & 0x80)


class DS3231(DS1307):
    name = "DS3231"
    has_temperature = True

    def write(self, t, wd):
        DS1307.write(self, t, wd)
        ctrl = self._read(0x0E, 2)
        # Oszillator einschalten (EOSC = 0) und "Strom war weg" löschen (OSF = 0)
        self._write(0x0E, (ctrl[0] & 0x7F, ctrl[1] & 0x7F))

    def lost_power(self):
        """True, wenn die Uhr seit dem letzten Stellen stehen geblieben ist."""
        return bool(self._read(0x0F, 1)[0] & 0x80)

    def temperature(self):
        """Temperatur im Modul in °C (Auflösung 0,25 °C, aktualisiert alle 64 s)."""
        b = self._read(0x11, 2)
        t = b[0] - 256 if b[0] & 0x80 else b[0]
        return t + (b[1] >> 6) * 0.25


class PCF8563(_Chip):
    name = "PCF8563"
    address = ADDR_PCF

    def read(self):
        b = self._read(0x02, 7)
        century = 100 if b[5] & 0x80 else 0
        return (2000 + century + bcd2dec(b[6]), bcd2dec(b[5] & 0x1F), bcd2dec(b[3] & 0x3F),
                bcd2dec(b[2] & 0x3F), bcd2dec(b[1] & 0x7F), bcd2dec(b[0] & 0x7F))

    def write(self, t, wd):
        y, m, d, h, mi, s = t[:6]
        self._write(0x00, (0x00,))      # STOP = 0: Uhr läuft
        # Wochentag 0 = Sonntag beim PCF8563
        self._write(0x02, (dec2bcd(s), dec2bcd(mi), dec2bcd(h), dec2bcd(d),
                           (wd + 1) % 7, dec2bcd(m), dec2bcd(y - 2000)))

    def lost_power(self):
        """True, wenn die Spannung zu niedrig war (VL-Bit) – Zeit unsicher."""
        return bool(self._read(0x02, 1)[0] & 0x80)


def _hour(b):
    """Stundenregister lesen – auch, wenn das Modul im 12-Stunden-Modus ist."""
    if b & 0x40:
        h = bcd2dec(b & 0x1F) % 12
        return h + 12 if b & 0x20 else h
    return bcd2dec(b & 0x3F)


CHIPS = {"DS3231": DS3231, "DS1307": DS1307, "PCF8563": PCF8563}


def detect(i2c, found):
    """Passenden Treiber für die gefundenen I²C-Adressen wählen oder None.

    DS3231 und DS1307 haben beide die Adresse 0x68. Unterschied: Der DS3231
    hat nur 19 Register und fängt danach wieder bei 0 an, der DS1307 hat
    dort freien Speicher. Liest man 22 Bytes am Stück, wiederholen sich beim
    DS3231 ab Byte 19 die ersten Bytes (Sekunde, Minute, Stunde)."""
    if ADDR_DS in found:
        b = i2c.readfrom_mem(ADDR_DS, 0x00, 22)
        if b[19:22] == b[0:3]:
            return DS3231(i2c)
        return DS1307(i2c)
    if ADDR_PCF in found:
        return PCF8563(i2c)
    return None
