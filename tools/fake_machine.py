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
    _out = set()                # Pins, die als Ausgang (Pin.OUT) angelegt wurden

    def __init__(self, num, mode=None, pull=None, value=None):
        self.num = num
        self.pull = pull
        if mode == Pin.OUT:
            Pin._out.add(num)
        elif mode is not None:
            Pin._out.discard(num)
        if num not in Pin._levels:
            # Ausgang startet wie auf dem ESP32 mit 0 (LED aus), Eingang mit
            # Pull-up auf 1 (Taster nicht gedrückt)
            Pin._levels[num] = 0 if (pull == Pin.PULL_DOWN or mode == Pin.OUT) else 1
        if value is not None:
            Pin._levels[num] = value

    def value(self, v=None):
        if v is None:
            return Pin._levels.get(self.num, 1)
        Pin._levels[self.num] = 1 if v else 0

    def __call__(self, v=None):
        return self.value(v)

    def on(self):
        self.value(1)

    def off(self):
        self.value(0)

    @classmethod
    def set_level(cls, num, level):
        cls._levels[num] = level


class ADC:
    """ADC-Nachbau (Poti, Lichtsensor ...). Wert setzen: ADC.set_value(34, 0..65535)
    oder eine Funktion ADC.set_value(34, lambda: ...)."""
    ATTN_0DB = 0
    ATTN_2_5DB = 1
    ATTN_6DB = 2
    ATTN_11DB = 3
    WIDTH_9BIT = 0
    WIDTH_10BIT = 1
    WIDTH_11BIT = 2
    WIDTH_12BIT = 3
    values = {}

    def __init__(self, pin, atten=None):
        self.num = pin.num if isinstance(pin, Pin) else pin
        if self.num not in (32, 33, 34, 35, 36, 37, 38, 39):
            raise ValueError("invalid Pin for ADC")

    @classmethod
    def set_value(cls, num, u16):
        cls.values[num] = u16

    def atten(self, a):
        pass

    def width(self, w):
        pass

    def read_u16(self):
        v = ADC.values.get(self.num, 32768)
        v = v() if callable(v) else v
        return max(0, min(65535, int(v)))

    def read(self):
        return self.read_u16() >> 4

    def read_uv(self):
        return self.read_u16() * 3300000 // 65535


class _I2CBase:
    devices = {}        # Adresse -> HD44780Emu (vom Test gesetzt)


class I2C(_I2CBase):

    def __init__(self, bus=0, sda=None, scl=None, freq=100000):
        self.freq = freq
        self.bus = bus

    def scan(self):
        return sorted(_I2CBase.devices.keys())

    def writeto(self, addr, data):
        dev = _I2CBase.devices.get(addr)
        if dev is None:
            raise OSError(19)   # ENODEV
        if dev.fail_next:
            dev.fail_next -= 1
            raise OSError(5)    # EIO: Störung simulieren
        if hasattr(dev, "i2c_write"):
            dev.i2c_write(bytes(data))
            return len(data)
        for b in bytes(data):
            dev.port_write(b)
        return len(data)

    def writevto(self, addr, bufs):
        return self.writeto(addr, b"".join(bytes(b) for b in bufs))


    def readfrom_mem(self, addr, reg, n):
        dev = _I2CBase.devices.get(addr)
        if dev is None or not hasattr(dev, "read_mem"):
            raise OSError(19)
        return dev.read_mem(reg, n)

    def writeto_mem(self, addr, reg, data):
        dev = _I2CBase.devices.get(addr)
        if dev is None or not hasattr(dev, "write_mem"):
            raise OSError(19)
        dev.write_mem(reg, bytes(data))


SoftI2C = I2C


# ---------------------------------------------------------------- OLED
class OLEDEmu:
    """SSD1306 / SH1106 am I²C-Bus: wertet Befehle und Bilddaten aus und
    merkt sich das Bild. pixel(x, y) gibt zurück, was man auf dem Glas sieht
    (mit Drehung, Invertierung und An/Aus)."""

    ARGS = {0x81: 1, 0x20: 1, 0x21: 2, 0x22: 2, 0xA8: 1, 0xD3: 1, 0xD5: 1, 0x8D: 1,
            0xDA: 1, 0xD9: 1, 0xDB: 1, 0xAD: 1, 0xA3: 2, 0x26: 6, 0x27: 6, 0x29: 5, 0x2A: 5}

    def __init__(self, chip="SSD1306", height=64):
        self.chip = chip
        self.width = 128
        self.height = height
        self.ram_w = 132 if chip == "SH1106" else 128
        self.ram = [bytearray(self.ram_w) for _ in range(8)]
        self.fail_next = 0
        self.on = False
        self.inverted = False
        self.contrast = 0x7F
        self.seg_remap = False
        self.com_dec = False
        self.mode = 2                   # nach dem Einschalten: Seitenmodus
        self.col, self.page = 0, 0
        self.col_range, self.page_range = (0, 127), (0, 7)
        self.commands = []              # alle Befehle (für Tests)
        self.data_bytes = 0             # Anzahl gesendeter Bildbytes
        self.writes = 0

    def i2c_write(self, data):
        self.writes += 1
        i = 0
        n = len(data)
        while i < n:
            ctrl = data[i]
            i += 1
            if ctrl & 0x40:                      # Daten
                if ctrl & 0x80:
                    self._data(data[i:i + 1])
                    i += 1
                    continue
                self._data(data[i:])
                return
            if ctrl & 0x80:                      # ein Befehl, dann wieder Steuerbyte
                i = self._cmd(data, i, single=True)
                continue
            while i < n:
                i = self._cmd(data, i)
            return

    def _cmd(self, data, i, single=False):
        c = data[i]
        k = self.ARGS.get(c, 0)
        args = data[i + 1:i + 1 + k]
        self.commands.append((c,) + tuple(args))
        if c == 0xAE:
            self.on = False
        elif c == 0xAF:
            self.on = True
        elif c in (0xA6, 0xA7):
            self.inverted = c == 0xA7
        elif c in (0xA0, 0xA1):
            self.seg_remap = c == 0xA1
        elif c in (0xC0, 0xC8):
            self.com_dec = c == 0xC8
        elif c == 0x81 and args:
            self.contrast = args[0]
        elif c == 0x20 and args:
            self.mode = args[0]
        elif c == 0x21 and len(args) == 2:
            self.col_range = (args[0], args[1])
            self.col = args[0]
        elif c == 0x22 and len(args) == 2:
            self.page_range = (args[0], args[1])
            self.page = args[0]
        elif 0xB0 <= c <= 0xB7:
            self.page = c & 7
        elif c <= 0x0F:
            self.col = (self.col & 0xF0) | c
        elif 0x10 <= c <= 0x1F:
            self.col = (self.col & 0x0F) | ((c & 0x0F) << 4)
        return i + 1 + k

    def _data(self, data):
        self.data_bytes += len(data)
        for b in data:
            if self.col < self.ram_w and self.page < 8:
                self.ram[self.page][self.col] = b
            if self.chip == "SSD1306" and self.mode == 0:
                if self.col >= self.col_range[1]:
                    self.col = self.col_range[0]
                    self.page = self.page + 1 if self.page < self.page_range[1] else self.page_range[0]
                else:
                    self.col += 1
            else:
                self.col = min(self.col + 1, self.ram_w - 1)

    def ram_pixel(self, col, row):
        return (self.ram[row >> 3][col] >> (row & 7)) & 1

    def pixel(self, x, y):
        """Was man an der Stelle (x, y) des Glases sieht: 1 = leuchtet."""
        if not self.on:
            return 0
        off = 2 if self.chip == "SH1106" else 0
        col = x + off if self.seg_remap else self.ram_w - 1 - off - x
        row = y if self.com_dec else self.height - 1 - y
        v = self.ram_pixel(col, row)
        return v ^ 1 if self.inverted else v

    def rows(self, on="#", off="."):
        return ["".join(on if self.pixel(x, y) else off for x in range(self.width))
                for y in range(self.height)]


def attach_oled(address=0x3C, chip="SSD1306", height=64):
    """Emuliertes OLED am Bus anmelden (zusätzlich zu den anderen Geräten)."""
    emu = OLEDEmu(chip, height)
    _I2CBase.devices[address] = emu
    return emu


# ---------------------------------------------------------------- Uhrzeitmodul
def _bcd(n):
    return ((n // 10) << 4) | (n % 10)


def _unbcd(b):
    return (b >> 4) * 10 + (b & 0x0F)


def _tage(y, m, d):
    """Tage seit 1970-01-01 (ohne datetime, läuft auch unter MicroPython)."""
    y -= m <= 2
    era = (y if y >= 0 else y - 399) // 400
    yoe = y - era * 400
    doy = (153 * (m + (-3 if m > 2 else 9)) + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


def _datum(z):
    """Umkehrung von _tage: (Jahr, Monat, Tag)."""
    z += 719468
    era = (z if z >= 0 else z - 146096) // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + (3 if mp < 10 else -9)
    return y + (m <= 2), m, d


class _Zeit:
    """Kleiner Ersatz für datetime.datetime (Jahr … Sekunde, weekday())."""

    def __init__(self, year, month, day, hour=0, minute=0, second=0):
        self.sek = _tage(year, month, day) * 86400 + hour * 3600 + minute * 60 + second
        self._teile()

    def _teile(self):
        tage, rest = divmod(self.sek, 86400)
        self.year, self.month, self.day = _datum(tage)
        self.hour, rest = divmod(rest, 3600)
        self.minute, self.second = divmod(rest, 60)
        self._wt = (tage + 3) % 7                  # 1970-01-01 war ein Donnerstag

    def weekday(self):
        return self._wt

    def tupel(self):
        return (self.year, self.month, self.day, self.hour, self.minute, self.second)

    def __eq__(self, other):            # auch mit datetime.datetime vergleichbar
        try:
            return self.tupel() == (other.year, other.month, other.day,
                                    other.hour, other.minute, other.second)
        except AttributeError:
            return False

    def __repr__(self):
        return "_Zeit({}, {}, {}, {}, {}, {})".format(*self.tupel())

    def plus(self, sekunden):
        z = _Zeit(1970, 1, 1)
        z.sek = self.sek + int(sekunden)
        z._teile()
        return z


class RTCChipEmu:
    """DS3231, DS1307 oder PCF8563 mit echten Registern. Die Zeit läuft mit
    der (simulierten) Uhr der Tests weiter."""

    def __init__(self, kind="DS3231", time=(2026, 12, 3, 14, 30, 0), lost_power=False):
        self.kind = kind
        self.size = {"DS3231": 0x13, "DS1307": 0x40, "PCF8563": 0x10}[kind]
        self.regs = bytearray(self.size)
        if kind == "DS1307":
            for i in range(0x08, 0x40):
                self.regs[i] = (i * 37 + 11) & 0xFF        # freier Speicher
        if kind == "DS3231":
            self.regs[0x0E] = 0x1C
            self.regs[0x11] = 21
            self.regs[0x12] = 0x80                          # 21,5 °C
        self.base = _Zeit(*time)
        self.t0 = _now()
        self.running = True
        self.fail = False
        self.reads = 0
        self.lost = lost_power
        if lost_power:
            self.base = _Zeit(2000, 1, 1)
            if kind == "DS3231":
                self.regs[0x0F] = 0x80
            self.running = kind != "DS1307"

    def current(self):
        if not self.running:
            return self.base
        return self.base.plus((_now() - self.t0) // 1000)

    def _time_regs(self):
        t = self.current()
        if self.kind == "PCF8563":
            return 0x02, [_bcd(t.second) | (0x80 if self.lost else 0), _bcd(t.minute),
                          _bcd(t.hour), _bcd(t.day), (t.weekday() + 1) % 7, _bcd(t.month),
                          _bcd(t.year - 2000)]
        return 0x00, [_bcd(t.second) | (0 if self.running else 0x80), _bcd(t.minute),
                      _bcd(t.hour), t.weekday() + 1, _bcd(t.day), _bcd(t.month),
                      _bcd(t.year - 2000)]

    def read_mem(self, reg, n):
        if self.fail:
            raise OSError(5)
        self.reads += 1
        start, vals = self._time_regs()
        for i, v in enumerate(vals):
            self.regs[start + i] = v
        out = bytearray()
        for i in range(n):
            out.append(self.regs[(reg + i) % self.size])    # DS3231: fängt bei 0 neu an
        return bytes(out)

    def write_mem(self, reg, data):
        if self.fail:
            raise OSError(5)
        for i, b in enumerate(data):
            self.regs[(reg + i) % self.size] = b
        start = 0x02 if self.kind == "PCF8563" else 0x00
        if reg <= start < reg + len(data):
            r = self.regs
            if self.kind == "PCF8563":
                self.lost = bool(r[2] & 0x80)
                vals = (r[8], r[7] & 0x1F, r[5], r[4], r[3], r[2] & 0x7F)
            else:
                self.running = not (self.kind == "DS1307" and r[0] & 0x80)
                vals = (r[6], r[5] & 0x1F, r[4], r[2] & 0x3F, r[1], r[0] & 0x7F)
            y, mo, d, h, mi, s = [_unbcd(v) for v in vals]
            self.base = _Zeit(2000 + y, mo, d, h, mi, s)
            self.t0 = _now()


def attach_rtc(kind="DS3231", time=(2026, 12, 3, 14, 30, 0), lost_power=False):
    """Uhrzeitmodul zusätzlich zum LCD an den Bus hängen."""
    emu = RTCChipEmu(kind, time, lost_power)
    _I2CBase.devices[0x51 if kind == "PCF8563" else 0x68] = emu
    return emu


class RTC:
    """machine.RTC: Systemuhr des ESP32. Läuft wie dort mit der (simulierten) Uhr weiter."""
    value = None
    gesetzt = 0             # _now() beim Stellen

    def datetime(self, t=None):
        if t is None:
            if RTC.value is None:
                return None
            y, mo, d, h, mi, s = systemzeit()
            z = _Zeit(y, mo, d, h, mi, s)
            return (y, mo, d, z.weekday(), h, mi, s, 0)
        RTC.value = tuple(t)
        RTC.gesetzt = _now()


def systemzeit():
    """(Jahr, Monat, Tag, Stunde, Minute, Sekunde) der Systemuhr – wie time.localtime()
    auf dem ESP32: nach machine.RTC().datetime(...) die gestellte Zeit, sonst ab
    1.1.2000 0:00 (so startet ein ESP32 ohne gestellte Uhr)."""
    if RTC.value is None:
        z = _Zeit(2000, 1, 1).plus(_now() // 1000)
    else:
        y, mo, d, _, h, mi, s = RTC.value[:7]
        z = _Zeit(y, mo, d, h, mi, s).plus((_now() - RTC.gesetzt) // 1000)
    return z.tupel()


def attach_lcd(cols=20, rows=4, address=0x27, pin_map=None, backlight_active_low=False,
               add=False):
    """Neues emuliertes LCD am Bus anmelden und zurückgeben.
    add=True: zusätzlich zu den vorhandenen Geräten (mehrere LCDs)."""
    emu = HD44780Emu(cols, rows, pin_map, backlight_active_low)
    if add:
        _I2CBase.devices[address] = emu
    else:
        _I2CBase.devices = {address: emu}
    return emu


def reset():
    _I2CBase.devices = {}
    Pin._levels = {}
    Pin._out = set()
    ADC.values = {}
    PWM.log = []
    PWM.active = {}
    I2S.instances = []
    RTC.value = None
    import sys
    pz = sys.modules.get("lcdlib.piezo")
    if pz is not None:                 # alte PWM-Objekte vergessen
        pz._pwm.clear()
        pz._hz.clear()
        pz._aktiv.clear()
        pz._laut[0] = 10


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


def install_micropython_time():
    """time-Modul am PC um die MicroPython-Befehle ergänzen
    (ticks_ms, ticks_us, ticks_diff, ticks_add, sleep_ms, sleep_us) und
    gc um mem_free/mem_alloc, damit Programme mit „from time import ticks_ms“ auch am PC laufen."""
    import gc as _gc
    import time as _time

    if not hasattr(_gc, "mem_free"):        # print(gc.mem_free()) wie auf dem ESP32
        _gc.mem_free = lambda: 100000
        _gc.mem_alloc = lambda: 20000
    if hasattr(_time, "ticks_ms"):
        return
    _time.ticks_ms = lambda: int(_time.monotonic() * 1000)
    _time.ticks_us = lambda: int(_time.monotonic() * 1000000)
    _time.ticks_diff = lambda a, b: a - b
    _time.ticks_add = lambda a, b: a + b
    _time.sleep_ms = lambda ms: _time.sleep(ms / 1000)
    _time.sleep_us = lambda us: _time.sleep(us / 1000000)
