# lcdlib.piezo – Piezo-Summer ganz einfach und OHNE Verzögerung.
#
#   from lcdlib import piezo
#
#   piezo.an(4)              # Ton an (Pin 4)  – sofort, kein Warten
#   piezo.aus(4)             # Ton aus
#   piezo.piep(4)            # kurzer Piep
#   piezo.ton(4, 440, 500)   # 440 Hz, 500 Millisekunden
#
# Warum ein eigenes Modul?  lcdlib.sound kann viel (Melodien im Hintergrund,
# I2S-Verstärker, WAV). Ein Verstärker mit Lautsprecher puffert den Ton aber
# vorher – dadurch kommt er etwas zu spät. piezo schaltet dagegen direkt den
# Pin um: Der Ton ist da, sobald der Befehl ausgeführt wird. Genau das braucht
# man z. B. für einen Reaktionstest.
#
# Anschluss: Piezo Plus an den Pin, Minus an GND. Kein LCD und kein init nötig.

from .core.errors import report as _report
from .utils import timing

STANDARD_HZ = 2000          # ~2 kHz: da sind die meisten Piezos am lautesten
_pwm = {}                   # Pin -> PWM (wird einmal angelegt, dann nur umgeschaltet)
_hz = {}                    # Pin -> zuletzt eingestellte Frequenz
_aktiv = {}                 # Pin -> Pin-Objekt (aktiver Summer: nur an/aus)
_laut = [10]                # Lautstärke 0..10


def _fehler(text):
    return _report(text, "TON-FEHLER")


# ================================================================ intern
def _pin_fehler(pin):
    """Text, wenn der Pin nicht geht, sonst None."""
    if isinstance(pin, bool) or not isinstance(pin, int):
        return ("Piezo: Der Pin muss eine Zahl sein, z. B. piezo.an(4).\n"
                "Bekommen: {!r}".format(pin))
    if pin < 0 or pin > 48:
        return "Piezo: GPIO {} gibt es nicht. Nimm z. B. Pin 4.".format(pin)
    if 34 <= pin <= 39:
        return ("Piezo: GPIO {} kann am ESP32 nur LESEN (nur Eingang).\n"
                "Für den Piezo einen Ausgang nehmen, z. B. 4, 5, 13, 16-19, 23."
                .format(pin))
    return _belegt(pin)


def _belegt(pin):
    try:
        from . import state
    except ImportError:                     # pragma: no cover
        return None
    for name, b in state.buttons.buttons.items():
        if getattr(b, "pin_number", None) == pin:
            return ("Piezo: GPIO {} ist schon die Taste '{}'.\n"
                    "Den Piezo an einen anderen Pin anschließen.".format(pin, name))
    lcd = state.lcd
    if lcd is not None and not getattr(lcd, "missing", False):
        if pin in (lcd.config.sda, lcd.config.scl):
            return ("Piezo: GPIO {} ist schon die LCD-Leitung (SDA/SCL).\n"
                    "Den Piezo an einen anderen Pin anschließen.".format(pin))
    return None


def _sound_freigeben(pin):
    """Benutzt lcdlib.sound denselben Pin, gibt sound ihn frei."""
    import sys
    snd = sys.modules.get("lcdlib.sound")
    if snd is not None and pin in snd._s.get("pins", ()):
        snd.deinit()


def _hol(pin):
    """PWM für den Pin (beim ersten Mal anlegen). None bei Fehler."""
    p = _pwm.get(pin)
    if p is not None:
        return p
    text = _pin_fehler(pin)
    if text:
        _fehler(text)
        return None
    _sound_freigeben(pin)
    try:
        from machine import Pin, PWM
        p = PWM(Pin(pin), freq=STANDARD_HZ, duty_u16=0)
    except Exception as e:
        _fehler("Piezo an Pin {} konnte nicht starten ({}).\n"
                "Anderen Pin versuchen, z. B. 4.".format(pin, e))
        return None
    _pwm[pin] = p
    _hz[pin] = STANDARD_HZ
    return p


def _duty():
    # 50 % Tastverhältnis ist am lautesten, kleiner = leiser
    return int(32768 * (_laut[0] / 10) ** 2)


def _zahl(wert, name, beispiel):
    if isinstance(wert, bool):
        raise ValueError
    try:
        return int(wert)
    except (TypeError, ValueError):
        raise ValueError("{} muss eine Zahl sein, z. B. {}".format(name, beispiel))


# ================================================================ Befehle
def bereit(pin):
    """Pin schon vorher vorbereiten (optional). Dann ist auch der allererste
    Ton ohne jede Verzögerung da."""
    if pin in _aktiv:
        return True
    return _hol(pin) is not None


def an(pin, hz=STANDARD_HZ):
    """Ton an – bleibt an, bis piezo.aus(pin) kommt. Kehrt sofort zurück."""
    try:
        hz = _zahl(hz, "Die Frequenz (hz)", "piezo.an(4, 1000)")
    except ValueError as e:
        return _fehler("Piezo: " + (str(e) or "Die Frequenz muss eine Zahl sein."))
    if hz <= 0:
        return aus(pin)
    if hz > 20000:
        return _fehler("Piezo: {} Hz ist zu hoch (höchstens 20000).\n"
                       "Gut hörbar: 200 bis 5000 Hz.".format(hz))
    if pin in _aktiv:
        _aktiv[pin].value(1 if _laut[0] > 0 else 0)
        return True
    p = _hol(pin)
    if p is None:
        return False
    if _hz.get(pin) != hz:
        p.freq(hz)
        _hz[pin] = hz
    p.duty_u16(_duty())
    return True


def aus(pin=None):
    """Ton aus. Ohne Pin: alle Piezos aus."""
    pins = list(_pwm) + list(_aktiv) if pin is None else [pin]
    for n in pins:
        if n in _aktiv:
            _aktiv[n].value(0)
        elif n in _pwm:
            _pwm[n].duty_u16(0)
    return True


def ton(pin, hz, ms=None):
    """Ton mit Frequenz hz. Mit ms: so lange spielen, dann aus (wartet).
    Ohne ms: Dauerton wie piezo.an()."""
    if ms is None:
        return an(pin, hz)
    try:
        ms = _zahl(ms, "Die Dauer (ms)", "piezo.ton(4, 440, 500)")
    except ValueError as e:
        return _fehler("Piezo: " + str(e))
    if ms < 0:
        return _fehler("Piezo: Die Dauer darf nicht negativ sein.")
    if not an(pin, hz):
        return False
    timing.sleep_ms(ms)
    aus(pin)
    return True


def piep(pin, ms=100, hz=STANDARD_HZ):
    """Kurzer Piep (Standard: 100 ms)."""
    return ton(pin, hz, ms)


def pause(ms):
    """Einfach warten (für Melodien zwischen zwei Tönen)."""
    timing.sleep_ms(ms)


def alarm(pin, mal=3, hz=2500):
    """Alarm: mehrmals schnell piepen."""
    for _ in range(int(mal)):
        if not ton(pin, hz, 150):
            return False
        timing.sleep_ms(100)
    return True


def melodie(pin, noten, tempo=120):
    """Melodie spielen (wartet bis fertig).
    noten: "C4 E4 G4 C5:2" (Notenschrift wie bei sound.play)
           oder Liste [(Hz, ms), ...]  – Hz 0 ist eine Pause."""
    from .sound import notes as _notes
    try:
        folge = _notes.parse(noten, tempo)
    except (ValueError, TypeError, IndexError) as e:
        return _fehler("Piezo: Melodie fehlerhaft bei '{}'.\n"
                       "Beispiel: piezo.melodie(4, \"C4 E4 G4 C5:2\")".format(e))
    for hz, ms in folge:
        if hz > 0:
            if not an(pin, hz):
                return False
            luecke = ms // 10 if ms >= 40 else 0      # kurze Pause zwischen Noten
            timing.sleep_ms(ms - luecke)
            aus(pin)
            timing.sleep_ms(luecke)
        else:
            aus(pin)
            timing.sleep_ms(ms)
    return True


def lautstaerke(stufe=None):
    """Lautstärke 0 (still) bis 10 (laut). Ohne Zahl: aktuelle Stufe."""
    if stufe is None:
        return _laut[0]
    try:
        stufe = _zahl(stufe, "Die Lautstärke", "piezo.lautstaerke(5)")
    except ValueError as e:
        return _fehler("Piezo: " + str(e))
    _laut[0] = max(0, min(10, stufe))
    for n, p in _pwm.items():           # laufende Töne gleich anpassen
        if p.duty_u16() > 0:
            p.duty_u16(_duty())
    return True


def aktiv(pin):
    """Für einen AKTIVEN Summer (piept von selbst, wenn Strom anliegt).
    Danach schalten an()/aus() den Pin nur ein und aus – die Tonhöhe
    bestimmt dann der Summer selbst."""
    text = _pin_fehler(pin)
    if text:
        return _fehler(text)
    _sound_freigeben(pin)
    p = _pwm.pop(pin, None)
    if p is not None:
        try:
            p.deinit()
        except Exception:
            pass
    from machine import Pin
    _aktiv[pin] = Pin(pin, Pin.OUT, value=0)
    return True


def ist_an(pin):
    """True, wenn am Pin gerade ein Ton läuft."""
    if pin in _aktiv:
        return bool(_aktiv[pin].value())
    p = _pwm.get(pin)
    return p is not None and p.duty_u16() > 0


def ende():
    """Alle Piezos aus und Pins freigeben."""
    aus()
    for p in _pwm.values():
        try:
            p.deinit()
        except Exception:
            pass
    _pwm.clear()
    _hz.clear()
    _aktiv.clear()


# Englische Namen (wie bei Arduino gewohnt)
on = an
off = aus
beep = piep
tone = ton
melody = melodie
volume = lautstaerke
prepare = bereit
active = aktiv
is_on = ist_an
stop = aus
deinit = ende
