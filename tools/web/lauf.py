# tools/web/lauf.py
# Laufzeit für den Browser-Simulator (simulator.html).
#
# Läuft im Browser in Pyodide (Python als WebAssembly) und verbindet:
#   - dein Programm (main.py) und lcdlib
#   - den Hardware-Nachbau tools/fake_machine.py (als Modul "machine")
#   - die Bauteile, die du auf der Webseite verdrahtest (LCD, OLED, Uhr,
#     LED, Taster, Piezo/Lautsprecher, Poti)
#
# Warten (time.sleep, sleep_ms, Schleifen mit Pin.value()) gibt die Kontrolle
# kurz an den Browser zurück. So bleibt die Seite bedienbar, und Tastendrücke
# kommen sofort im Programm an. Die Verbindung zum Browser steckt in der
# "Bruecke"; ohne Browser (Tests) läuft eine einfache Ersatz-Brücke.

import json
import os
import sys
import time as _time

try:
    import fake_machine as fm               # im Browser: liegt neben lauf.py
except ImportError:                         # am PC (Tests): tools/fake_machine.py
    from tools import fake_machine as fm


# ---------------------------------------------------------------- Brücke
class Bruecke:
    """Ohne Browser: echte Zeit, keine Eingaben. Tests ersetzen das."""

    def jetzt_ms(self):
        return _time.monotonic() * 1000

    def warten(self, ms):
        _time.sleep(max(0, ms) / 1000)

    def eingaben(self):
        return []

    def zeigen(self, text):
        pass

    def stopp(self):
        return False


class JsBruecke(Bruecke):
    """Im Browser: Verbindung zur Webseite (window.SIM)."""

    def __init__(self):
        import js
        from pyodide.ffi import run_sync
        self.sim = js.SIM
        self.perf = js.performance
        self.run_sync = run_sync

    def jetzt_ms(self):
        return self.perf.now()

    def warten(self, ms):
        # gibt den Browser frei (JSPI): Klicks, Bild, Ton laufen weiter
        self.run_sync(self.sim.warte(ms))

    def eingaben(self):
        s = self.sim.eingabenHolen()
        return json.loads(s) if s else []

    def zeigen(self, text):
        self.sim.zeigen(text)

    def stopp(self):
        return bool(self.sim.stopp)


BR = Bruecke()

NACHSEHEN_MS = 4        # Schleifen ohne sleep: so oft den Browser fragen
ZEIGEN_MS = 33          # Bild höchstens ~30-mal pro Sekunde schicken

_t = {"sync": -1e18, "zeigen": -1e18}
_aufbau = {"bauteile": []}
_busse = {}             # (sda, scl) -> {Adresse: Gerät}
_geraete = {}           # Bauteil-id -> Gerät (LCD/OLED/Uhr)
_letztes = [None]
_alt = {}               # ersetzte Funktionen (werden am Ende zurückgesetzt)


# ---------------------------------------------------------------- Zeit
def sync(zeigen=False):
    """Eingaben holen, auf STOP prüfen und (ab und zu) das Bild schicken."""
    for e in BR.eingaben():
        _eingabe(e)
    if BR.stopp():
        raise KeyboardInterrupt()
    jetzt = BR.jetzt_ms()
    if zeigen or jetzt - _t["zeigen"] >= ZEIGEN_MS:
        _t["zeigen"] = jetzt
        bild = json.dumps(zustand())
        if bild != _letztes[0]:
            _letztes[0] = bild
            BR.zeigen(bild)
    _t["sync"] = BR.jetzt_ms()


def nachsehen():
    """Aus Schleifen ohne sleep (z. B. while Pin.value() == 1: pass)."""
    if BR.jetzt_ms() - _t["sync"] >= NACHSEHEN_MS:
        BR.warten(0)
        sync()


def sleep_ms(ms):
    ms = float(ms)
    if ms < 0:
        raise ValueError("sleep length must be non-negative")
    if ms < 2:                      # winzige Pausen (z. B. sleep(0.0001))
        nachsehen()
        return
    ende = BR.jetzt_ms() + ms
    while True:
        rest = ende - BR.jetzt_ms()
        if rest <= 0:
            break
        BR.warten(min(rest, 40))
        sync()


def sleep(s):
    sleep_ms(float(s) * 1000)


def sleep_us(us):
    sleep_ms(float(us) / 1000)


def ticks_ms():
    nachsehen()
    return int(BR.jetzt_ms())


def ticks_us():
    nachsehen()
    return int(BR.jetzt_ms() * 1000)


def ticks_diff(a, b):
    return a - b


def ticks_add(a, b):
    return a + b


def _zeit_einbauen():
    import gc
    sachen = {"sleep": sleep, "sleep_ms": sleep_ms, "sleep_us": sleep_us,
              "ticks_ms": ticks_ms, "ticks_us": ticks_us,
              "ticks_diff": ticks_diff, "ticks_add": ticks_add}
    for name, f in sachen.items():
        _alt[("time", name)] = getattr(_time, name, None)
        setattr(_time, name, f)
    if not hasattr(gc, "mem_free"):
        gc.mem_free = lambda: 100000
        gc.mem_alloc = lambda: 20000
    from lcdlib.utils import timing
    for name in ("ticks_ms", "ticks_diff", "sleep_ms"):
        _alt[("timing", name)] = getattr(timing, name)
        setattr(timing, name, sachen[name])


def _zeit_zurueck():
    timing = sys.modules.get("lcdlib.utils.timing")
    for (wo, name), f in _alt.items():
        ziel = _time if wo == "time" else timing
        if ziel is None:
            continue
        if f is None:
            if hasattr(ziel, name):
                delattr(ziel, name)
        else:
            setattr(ziel, name, f)
    _alt.clear()


# ---------------------------------------------------------------- Hardware
def _nr(p):
    if p is None:
        return None
    return getattr(p, "num", p)


# Standard-Pins von I2C(0) und I2C(1) auf dem ESP32 (MicroPython)
_I2C_STANDARD = {0: (19, 18), 1: (26, 25)}


_I2C_BASIS = getattr(fm, "_I2C_ORIGINAL", fm.I2C)
fm._I2C_ORIGINAL = _I2C_BASIS


class WebI2C(_I2C_BASIS):
    """I²C-Bus, der nur die Geräte sieht, die an GENAU diesen Pins hängen.
    Falsch verdrahtet -> OSError 19 (kein Gerät), wie am echten ESP32."""

    def __init__(self, bus=0, sda=None, scl=None, freq=100000):
        if not isinstance(bus, int):          # SoftI2C(sda=..., scl=...)
            bus, sda, scl = 0, bus, sda
        _I2C_BASIS.__init__(self, bus, sda, scl, freq)
        std = _I2C_STANDARD.get(bus, (None, None))
        self.pins = (_nr(sda) if sda is not None else std[0],
                     _nr(scl) if scl is not None else std[1])

    def _mit(self, name, *args):
        alt = fm._I2CBase.devices
        fm._I2CBase.devices = _busse.get(self.pins, {})
        try:
            return getattr(_I2C_BASIS, name)(self, *args)
        finally:
            fm._I2CBase.devices = alt

    def scan(self):
        return self._mit("scan")

    def writeto(self, addr, data):
        return self._mit("writeto", addr, data)

    def writevto(self, addr, bufs):
        return self._mit("writevto", addr, bufs)

    def readfrom_mem(self, addr, reg, n):
        return self._mit("readfrom_mem", addr, reg, n)

    def writeto_mem(self, addr, reg, data):
        return self._mit("writeto_mem", addr, reg, data)


_pin_value = getattr(fm, "_PIN_VALUE_ORIGINAL", fm.Pin.value)
fm._PIN_VALUE_ORIGINAL = _pin_value


def _value(self, v=None):
    if v is None:
        nachsehen()
    return _pin_value(self, v)


def _netz_ersatz():
    """network-Ersatz, damit WLAN-Programme nicht abstürzen."""
    import types
    net = types.ModuleType("network")
    net.STA_IF, net.AP_IF = 0, 1

    class WLAN:
        def __init__(self, *a):
            self._c = False

        def active(self, *a):
            return True

        def connect(self, *a, **k):
            self._c = True

        def isconnected(self):
            return self._c

        def ifconfig(self, *a):
            return ("192.168.4.2", "255.255.255.0", "192.168.4.1", "8.8.8.8")

        def disconnect(self):
            self._c = False

        def status(self, *a):
            return 1010 if self._c else 1000

    net.WLAN = WLAN
    return net


def aufbauen(aufbau):
    """Verdrahtung von der Webseite übernehmen und die Geräte anlegen."""
    global _aufbau
    _aufbau = aufbau or {"bauteile": []}
    fm.reset()
    _busse.clear()
    _geraete.clear()
    jetzt = tuple(_aufbau.get("jetzt") or _time.localtime()[:6])
    for b in _aufbau["bauteile"]:
        art = b.get("art")
        if art in ("lcd", "oled", "uhr"):
            bus = _busse.setdefault((b.get("sda"), b.get("scl")), {})
            if art == "lcd":
                emu = fm.HD44780Emu(b.get("cols", 20), b.get("rows", 4))
                adr = b.get("adresse", 0x27)
            elif art == "oled":
                emu = fm.OLEDEmu(b.get("chip", "SSD1306"))
                adr = b.get("adresse", 0x3C)
            else:
                kind = b.get("chip", "DS3231")
                emu = fm.RTCChipEmu(kind, jetzt)
                adr = 0x51 if kind == "PCF8563" else 0x68
            bus[adr] = emu
            _geraete[b["id"]] = emu
        elif art == "taster" and b.get("pin") is not None:
            fm.Pin._levels[b["pin"]] = 1            # nicht gedrückt (Pull-up)
        elif art == "poti" and b.get("pin") is not None:
            fm.ADC.values[b["pin"]] = int(b.get("wert", 32768))


def _eingabe(e):
    t = e.get("t")
    if t == "pin":
        fm.Pin._levels[e["pin"]] = 1 if e["wert"] else 0
    elif t == "adc":
        fm.ADC.values[e["pin"]] = int(e["wert"])


def zustand():
    """Alles, was die Webseite zeichnet (LCD, OLED, LEDs, Töne)."""
    lcd, oled = {}, {}
    for b in _aufbau["bauteile"]:
        emu = _geraete.get(b.get("id"))
        if emu is None:
            continue
        if b["art"] == "lcd":
            pos = emu.cursor_pos() if (emu.cursor or emu.blink) else None
            lcd[b["id"]] = {
                "an": emu.display, "licht": emu.backlight,
                "zeilen": [list(emu.codes(r)) for r in range(emu.rows)],
                "cg": list(emu.cgram), "cursor": list(pos) if pos else None,
                "blink": emu.blink}
        elif b["art"] == "oled":
            oled[b["id"]] = {
                "an": emu.on, "inv": emu.inverted, "remap": emu.seg_remap,
                "comdec": emu.com_dec, "chip": emu.chip, "kontrast": emu.contrast,
                "ram": "".join(bytes(p).hex() for p in emu.ram)}
    pins = {str(p): fm.Pin._levels.get(p, 0) for p in fm.Pin._out}
    pwm = {str(p): [o._freq, o._duty] for p, o in fm.PWM.active.items()}
    return {"lcd": lcd, "oled": oled, "pins": pins, "pwm": pwm}


def schrift():
    """LCD-Zeichensatz (5 Spalten je Zeichen) für die Webseite – aus der
    OLED-Schrift von lcdlib, ROM-Sonderzeichen wie auf dem echten LCD (A00)."""
    from lcdlib.oled import font
    out = {}
    for code in range(0x20, 0x100):
        if 0x20 <= code < 0x7E and code != 0x5C:
            ch = chr(code)
        else:
            ch = fm.ROM_TO_TEXT.get(code)
            if ch is None:
                continue
        out[str(code)] = list(font.glyph(ch))
    return json.dumps(out)


# ---------------------------------------------------------------- Start
def _module_vergessen():
    for name in list(sys.modules):
        if name == "lcdlib" or name.startswith("lcdlib.") or name in ("machine", "network"):
            del sys.modules[name]


def starten(code, aufbau, pfad="main.py", frisch=True):
    """Programm ausführen. Gibt zurück: "fertig", "gestoppt" oder "fehler"."""
    if frisch:
        _module_vergessen()
    _t["sync"] = _t["zeigen"] = -1e18
    _letztes[0] = None
    fm.I2C = fm.SoftI2C = WebI2C
    fm.Pin.value = _value
    sys.modules["machine"] = fm
    sys.modules["network"] = _netz_ersatz()
    aufbauen(aufbau)
    _zeit_einbauen()
    with open(pfad, "w", encoding="utf-8") as f:
        f.write(code)
    import types
    alt_main = sys.modules.get("__main__")
    m = types.ModuleType("__main__")
    m.__file__ = os.path.abspath(pfad)
    sys.modules["__main__"] = m
    from lcdlib import state as st
    st.in_run += 1                  # Fehler erklären wir hier (mit ganzem Weg)
    ergebnis = "fertig"
    try:
        sync(zeigen=True)
        exec(compile(code, m.__file__, "exec"), m.__dict__)
    except KeyboardInterrupt:
        ergebnis = "gestoppt"
        print("■ Programm gestoppt.")
    except SystemExit:
        pass
    except Exception as e:          # noqa: BLE001 – jede Art erklären
        ergebnis = "fehler"
        from lcdlib import hilfe
        try:
            hilfe.crash(e, [n for n in m.__dict__ if not n.startswith("__")])
        except Exception:           # Hilfe selbst kaputt: wenigstens die Meldung
            import traceback
            traceback.print_exc()
    finally:
        st.in_run = max(0, st.in_run - 1)
        for p in list(fm.PWM.active):       # Töne aus, Bild bleibt stehen
            fm.PWM.active[p]._duty = 0
        try:
            BR.zeigen(json.dumps(zustand()))        # letztes Bild
        except Exception:
            pass
        _zeit_zurueck()
        fm.Pin.value = _pin_value
        if alt_main is not None:
            sys.modules["__main__"] = alt_main
    return ergebnis


def browser_starten(code, aufbau_json):
    """Einstieg von der Webseite aus."""
    global BR
    if not isinstance(BR, JsBruecke):
        BR = JsBruecke()
    return starten(code, json.loads(aufbau_json))
