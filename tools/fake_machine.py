# tools/fake_machine.py
# Ersatz für das MicroPython-Modul "machine" am PC.
#
# Enthält einen Emulator für ein HD44780-LCD mit PCF8574-Adapter: Er
# dekodiert die echten I²C-Bytes (4-Bit-Modus) genau wie das LCD und
# speichert DDRAM/CGRAM. So können Tests und der Simulator prüfen, was
# wirklich auf dem Display stehen würde.
#
# Verwendung:  import sys; from tools import fake_machine
#              sys.modules["machine"] = fake_machine

ROW_OFFSETS_20 = (0x00, 0x40, 0x14, 0x54)
ROW_OFFSETS_16x4 = (0x00, 0x40, 0x10, 0x50)

# Unicode-Darstellung einiger A00-ROM-Zeichen (für screen_text())
ROM_TO_TEXT = {0xE1: "ä", 0xEF: "ö", 0xF5: "ü", 0xE2: "ß", 0xDF: "°", 0xE4: "µ",
               0x7E: "→", 0x7F: "←", 0xFF: "█", 0x5C: "¥", 0xA5: "·"}


class HD44780Emu:
    def __init__(self, cols=20, rows=4, pin_map=None, backlight_active_low=False):
        m = {"rs": 0, "rw": 1, "en": 2, "bl": 3, "d4": 4, "d5": 5, "d6": 6, "d7": 7}
        if pin_map:
            m.update(pin_map)
        self.pin_map = m
        self.bl_low = backlight_active_low
        self.fail_next = 0          # Anzahl folgender writeto()-Aufrufe, die scheitern
        self.cols = cols
        self.rows = rows
        self.offsets = ROW_OFFSETS_16x4 if (cols, rows) == (16, 4) else ROW_OFFSETS_20
        self.ddram = bytearray([0x20] * 128)
        self.cgram = bytearray(64)
        self.addr = 0
        self.in_cgram = False
        self.four_bit = False
        self.pending = None       # High-Nibble wartet auf Low-Nibble
        self.last = 0
        self.backlight = False
        self.display = False
        self.cursor = False
        self.blink = False
        self.entry_inc = True
        self.entry_shift = False
        self.shift = 0
        self.commands = []
        self.data_writes = 0

    # PCF8574-Byte empfangen
    def _bit(self, value, name):
        return bool(value & (1 << self.pin_map[name]))

    def port_write(self, value):
        self.backlight = self._bit(value, "bl") != self.bl_low
        # fallende Flanke an E übernimmt die Daten
        if self._bit(self.last, "en") and not self._bit(value, "en"):
            nib = 0
            for i, name in enumerate(("d4", "d5", "d6", "d7")):
                if self._bit(self.last, name):
                    nib |= 1 << (4 + i)
            self._latch(nib, self._bit(self.last, "rs"))
        self.last = value

    def _latch(self, nibble, rs):
        if not self.four_bit:
            # Initialisierungsphase (8-Bit-Modus, nur oberes Nibble zählt)
            if nibble == 0x20:
                self.four_bit = True
            return
        if self.pending is None:
            self.pending = nibble
            return
        value = self.pending | (nibble >> 4)
        self.pending = None
        if rs:
            self._data(value)
        else:
            self._command(value)

    def _command(self, c):
        self.commands.append(c)
        if c == 0x01:
            self.ddram[:] = bytearray([0x20] * 128)
            self.addr = 0
            self.in_cgram = False
            self.shift = 0
            self.entry_inc = True
        elif c & 0xFE == 0x02:
            self.addr = 0
            self.in_cgram = False
            self.shift = 0
        elif c & 0xFC == 0x04:
            self.entry_inc = bool(c & 0x02)
            self.entry_shift = bool(c & 0x01)
        elif c & 0xF8 == 0x08:
            self.display = bool(c & 0x04)
            self.cursor = bool(c & 0x02)
            self.blink = bool(c & 0x01)
        elif c & 0xF0 == 0x10:
            if c & 0x08:
                self.shift += 1 if (c & 0x04) else -1
            else:
                self.addr += 1 if (c & 0x04) else -1
        elif c & 0xE0 == 0x20:
            if not (c & 0x10):
                self.four_bit = True
        elif c & 0xC0 == 0x40:
            self.in_cgram = True
            self.addr = c & 0x3F
        elif c & 0x80:
            self.in_cgram = False
            self.addr = c & 0x7F

    def _data(self, v):
        self.data_writes += 1
        if self.in_cgram:
            self.cgram[self.addr & 0x3F] = v & 0x1F
            self.addr = (self.addr + 1) & 0x3F
        else:
            self.ddram[self.addr & 0x7F] = v
            self.addr = (self.addr + (1 if self.entry_inc else -1)) & 0x7F
            if self.entry_shift:
                self.shift += -1 if self.entry_inc else 1

    # ---------------------------------------------------------- Auswertung
    def codes(self, row):
        o = self.offsets[row]
        return bytes(self.ddram[o:o + self.cols])

    def glyph(self, slot):
        return bytes(self.cgram[slot * 8: slot * 8 + 8])

    def cursor_pos(self):
        for r in range(self.rows):
            o = self.offsets[r]
            if o <= self.addr < o + self.cols:
                return (self.addr - o, r)
        return None

    def screen_text(self, glyph_names=None):
        """Bildschirm als Liste von Zeilen. Eigene Zeichen werden über
        ihr Pixelmuster erkannt (glyph_names: {Muster: Text})."""
        glyph_names = glyph_names or {}
        out = []
        for r in range(self.rows):
            s = ""
            for c in self.codes(r):
                if c < 8:
                    s += glyph_names.get(self.glyph(c), "#")
                elif 0x20 <= c < 0x7E and c != 0x5C:
                    s += chr(c)
                else:
                    s += ROM_TO_TEXT.get(c, "?")
            out.append(s)
        return out


class Pin:
    IN = 1
    OUT = 2
    PULL_UP = 1
    PULL_DOWN = 2
    IRQ_FALLING = 2
    IRQ_RISING = 1
    _levels = {}

    def __init__(self, num, mode=None, pull=None, value=None):
        self.num = num
        self.pull = pull
        if num not in Pin._levels:
            Pin._levels[num] = 0 if pull == Pin.PULL_DOWN else 1
        if value is not None:
            Pin._levels[num] = value

    def value(self, v=None):
        if v is None:
            return Pin._levels.get(self.num, 1)
        Pin._levels[self.num] = 1 if v else 0

    def __call__(self, v=None):
        return self.value(v)

    @classmethod
    def set_level(cls, num, level):
        cls._levels[num] = level


class _I2CBase:
    devices = {}        # Adresse -> HD44780Emu (vom Test gesetzt)


class I2C(_I2CBase):

    def __init__(self, bus=0, sda=None, scl=None, freq=100000):
        self.freq = freq

    def scan(self):
        return sorted(_I2CBase.devices.keys())

    def writeto(self, addr, data):
        dev = _I2CBase.devices.get(addr)
        if dev is None:
            raise OSError(19)   # ENODEV
        if dev.fail_next:
            dev.fail_next -= 1
            raise OSError(5)    # EIO: Störung simulieren
        for b in bytes(data):
            dev.port_write(b)
        return len(data)


SoftI2C = I2C


def attach_lcd(cols=20, rows=4, address=0x27, pin_map=None, backlight_active_low=False):
    """Neues emuliertes LCD am Bus anmelden und zurückgeben."""
    emu = HD44780Emu(cols, rows, pin_map, backlight_active_low)
    _I2CBase.devices = {address: emu}
    return emu


def reset():
    _I2CBase.devices = {}
    Pin._levels = {}
    PWM.log = []
    PWM.active = {}
    I2S.instances = []


def _now():
    from lcdlib.utils import timing
    return timing.ticks_ms()


class PWM:
    """PWM-Nachbau. PWM.log: (Zeit_ms, Pin, Frequenz, duty_u16) bei jeder Änderung."""
    log = []
    active = {}

    def __init__(self, pin, freq=None, duty_u16=None):
        self.pin = pin.num
        self._freq = freq or 1000
        self._duty = duty_u16 or 0
        self.deinited = False
        PWM.active[self.pin] = self
        self._log()

    def _log(self):
        PWM.log.append((_now(), self.pin, self._freq, self._duty))

    def freq(self, f=None):
        if f is None:
            return self._freq
        if not 1 <= f <= 40000000:
            raise ValueError("freq")
        self._freq = int(f)
        self._log()

    def duty_u16(self, d=None):
        if d is None:
            return self._duty
        if not 0 <= d <= 65535:
            raise ValueError("duty")
        self._duty = int(d)
        self._log()

    def deinit(self):
        self.deinited = True
        self._duty = 0
        PWM.active.pop(self.pin, None)

    @classmethod
    def sounding(cls, pin=None):
        """(Frequenz) des gerade hörbaren Tons oder 0."""
        for p, obj in cls.active.items():
            if (pin is None or p == pin) and obj._duty > 0:
                return obj._freq
        return 0


class I2S:
    """I2S-Nachbau. Schreibt sofort; merkt sich Format und alle Daten."""
    TX = 0
    RX = 1
    MONO = 0
    STEREO = 1
    instances = []

    def __init__(self, id, sck=None, ws=None, sd=None, mode=None, bits=16, format=None,
                 rate=16000, ibuf=8000):
        if bits not in (8, 16, 32):
            raise ValueError("bits")
        self.id = id
        self.pins = (sck.num, ws.num, sd.num)
        self.bits = bits
        self.format = format
        self.rate = rate
        self.ibuf = ibuf
        self.data = bytearray()
        self.writes = []            # (Zeit_ms, Anzahl Bytes)
        self.deinited = False
        I2S.instances.append(self)

    def write(self, buf):
        if self.deinited:
            raise OSError("I2S beendet")
        b = bytes(buf)
        self.data += b
        self.writes.append((_now(), len(b)))
        return len(b)

    def deinit(self):
        self.deinited = True

    @staticmethod
    def shift(buf, bits, shift):
        import array
        a = array.array("h" if bits == 16 else "i")
        a.frombytes(bytes(buf))
        for i in range(len(a)):
            a[i] = a[i] << shift if shift > 0 else a[i] >> -shift
        buf[:] = a.tobytes()


class SPI:
    def __init__(self, *a, **k):
        pass


def freq(*a):
    return 240000000


def unique_id():
    return b"\x01\x02\x03\x04\x05\x06"
