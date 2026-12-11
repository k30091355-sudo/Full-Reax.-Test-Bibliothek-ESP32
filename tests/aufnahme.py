# Aufnahme für den MicroPython-Vergleich (tests/test_micropython.py):
# Während ein Beispiel in den PC-Tests läuft, wird jeder Eingriff von außen
# (Taster-Pin, Tastendruck, Tastatur-Auswahl, Poti-Wert, Zufallszahl) mit dem
# Zeitpunkt (Nummer des simulierten Wartens) festgehalten – dazu, was auf dem
# LCD steht, welche Töne kamen und was in der Konsole stand.
# tools/mp_wiedergabe.py spielt das unter MicroPython genau so ab.
import os
import sys

AKTIV = None            # Liste der Aufnahmen, solange aufgenommen wird
_lauf = {}              # das gerade laufende Beispiel


def start():
    global AKTIV
    AKTIV = []
    return AKTIV


def stop():
    global AKTIV
    a = AKTIV
    AKTIV = None
    return a


def _schirm(rig):
    return [rig.emu.codes(y).hex() for y in range(rig.emu.rows)]


def _oleds():
    from tools import fake_machine
    out = []
    for adr in sorted(fake_machine._I2CBase.devices):
        d = fake_machine._I2CBase.devices[adr]
        if isinstance(d, fake_machine.OLEDEmu):
            out.append(b"".join(d.ram).hex())
    return out


def ereignis(art, *werte):
    """Einen Eingriff festhalten (vor dem Ausführen)."""
    rec = _lauf.get("rec")
    if rec is None:
        return
    rig = _lauf["rig"]
    rec["ereignisse"].append([rig.steps - _lauf["schritt0"], art] + list(werte)
                             + [_schirm(rig)])


class Sel:
    """Tastatur-Feld direkt auswählen (wie in den Tests), mit Aufnahme."""

    def __init__(self, wert, art):
        self.wert = wert
        self.art = art

    def __call__(self):
        from lcdlib import state
        cur = state.nav.current().cursor           # AttributeError: noch nicht offen
        ereignis("sel", self.wert, self.art)
        cur.select(self.wert, self.art)


class _Tee:
    def __init__(self, ziel, puffer):
        self.ziel = ziel
        self.puffer = puffer

    def write(self, s):
        self.puffer.append(s)
        return self.ziel.write(s)

    def flush(self):
        self.ziel.flush()

    def __getattr__(self, name):
        return getattr(self.ziel, name)


def beginn(rig, pfad, setup):
    """Vor dem Start des Beispiels aufrufen (nur aktiv während einer Aufnahme)."""
    if AKTIV is None:
        return
    import random
    from lcdlib import lists, state
    from tools import fake_machine
    listen = {}
    ordner = lists.folder()
    if os.path.isdir(ordner):
        for f in sorted(os.listdir(ordner)):
            listen[f] = open(os.path.join(ordner, f), encoding="utf-8").read()
    rec = {"datei": os.path.relpath(pfad, _root()).replace(os.sep, "/"),
           "setup": dict(setup, listen=listen, takt=rig.clock.t,
                         sd_umleiten=_sd_umgeleitet(),
                         adc=dict((str(k), v) for k, v in fake_machine.ADC.values.items()
                                  if not callable(v))),
           "ereignisse": [], "zufall": [], "konsole": []}
    AKTIV.append(rec)
    _lauf.clear()
    _lauf.update(rec=rec, rig=rig, schritt0=rig.steps, pwm0=len(fake_machine.PWM.log),
                 alt={})
    alt = _lauf["alt"]
    # Eingriffe von außen mitschreiben
    alt["set_level"] = fake_machine.Pin.__dict__["set_level"]
    alt["set_value"] = fake_machine.ADC.__dict__["set_value"]

    def set_level(cls, num, level):
        ereignis("pin", num, level)
        fake_machine.Pin._levels[num] = level

    def set_value(cls, num, u16):
        if not callable(u16):
            ereignis("adc", num, u16)
        fake_machine.ADC.values[num] = u16

    fake_machine.Pin.set_level = classmethod(set_level)
    fake_machine.ADC.set_value = classmethod(set_value)
    b = state.buttons
    alt["inject"] = b.inject
    echt_inject = b.inject

    def inject(name, kind="press"):
        ereignis("key", name, kind)
        return echt_inject(name, kind)

    b.inject = inject
    # Zufallszahlen mitschreiben (die Werte spielt die Wiedergabe genau so ab)
    for n in ("randint", "choice", "random", "randrange", "uniform"):
        f = getattr(random, n)
        alt["random." + n] = f

        def hülle(*a, _f=f, _n=n):
            v = _f(*a)
            rec["zufall"].append(v)
            return v
        setattr(random, n, hülle)
    alt["stdout"] = sys.stdout
    sys.stdout = _Tee(sys.stdout, rec["konsole"])


def ende(rig, beendet):
    rec = _lauf.get("rec")
    if rec is None:
        return
    import random
    from lcdlib import state
    from tools import fake_machine
    alt = _lauf["alt"]
    sys.stdout = alt["stdout"]
    fake_machine.Pin.set_level = alt["set_level"]
    fake_machine.ADC.set_value = alt["set_value"]
    state.buttons.inject = alt["inject"]
    for n in ("randint", "choice", "random", "randrange", "uniform"):
        setattr(random, n, alt["random." + n])
    rec["konsole"] = "".join(rec["konsole"])
    rec["schritte"] = rig.steps - _lauf["schritt0"]
    rec["beendet"] = beendet
    rec["schirm"] = _schirm(rig)
    rec["oleds"] = _oleds()
    rec["toene"] = [list(e) for e in fake_machine.PWM.log[_lauf["pwm0"]:]]
    _lauf.clear()


def _sd_umgeleitet():
    """False oder der Name der Ersatzfunktion für sd.init (z. B. "ohne_karte")."""
    from lcdlib import sd
    name = getattr(sd.init, "__name__", "")
    return False if name == "init" else name


def _root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
