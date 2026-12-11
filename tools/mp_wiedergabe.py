# Wiedergabe einer Aufnahme (tests/aufnahme.py) – läuft unter MicroPython UND CPython.
#
#   micropython tools/mp_wiedergabe.py aufnahme.json ergebnis.json arbeitsordner repo-ordner
#
# Das Beispiel läuft mit nachgebauter Hardware (tools/fake_machine.py) und einer
# simulierten Uhr. Jeder Eingriff (Taster, Tastendruck, Poti, Zufallszahl) kommt
# genau beim gleichen simulierten Warten wie bei der Aufnahme. Ins Ergebnis kommt,
# was auf dem LCD stand (bei jedem Eingriff und am Ende), die Töne und die OLED-Bilder.
# Die Konsolenausgabe des Beispiels geht ganz normal nach stdout.
# tests/test_micropython.py vergleicht das mit der Aufnahme aus den PC-Tests.
import sys

AUFNAHME, ERGEBNIS, ARBEIT, WURZEL = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.insert(0, WURZEL + "/tools")
sys.path.insert(0, WURZEL)

import json  # noqa: E402
import os  # noqa: E402
import binascii  # noqa: E402

import fake_machine  # noqa: E402
sys.modules["machine"] = fake_machine

import lcdlib  # noqa: E402
from lcdlib import lists, state  # noqa: E402
from lcdlib.utils import timing  # noqa: E402


class Ende(BaseException):
    pass


class Modul:
    """Ersatz-Modul (time, random) für die Beispiele."""


def hexa(b):
    return binascii.hexlify(bytes(b)).decode()


def ordner_anlegen(pfad):
    teil = ""
    for p in pfad.strip("/").split("/"):
        teil += "/" + p
        try:
            os.mkdir(teil)
        except OSError:
            pass


def main():
    rec = json.load(open(AUFNAHME))
    setup = rec["setup"]
    erg = {"schirme": [], "fehler": None}
    takt = [1000]
    schritt = [0]
    zaehlen = [False]
    ereignisse = rec["ereignisse"]
    pos = [0]
    emu = None

    def schirm():
        return [hexa(emu.codes(y)) for y in range(emu.rows)]

    def anwenden(e):
        art = e[1]
        if art == "pin":
            fake_machine.Pin._levels[e[2]] = e[3]
        elif art == "adc":
            fake_machine.ADC.values[e[2]] = e[3]
        elif art == "key":
            echt_inject(e[2], e[3])
        elif art == "sel":
            state.nav.current().cursor.select(e[2], e[3])

    def warten(ms):
        takt[0] += max(1, int(ms))
        if not zaehlen[0]:
            return
        schritt[0] += 1
        while pos[0] < len(ereignisse) and ereignisse[pos[0]][0] == schritt[0]:
            e = ereignisse[pos[0]]
            erg["schirme"].append(schirm())
            pos[0] += 1
            anwenden(e)
        if not rec["beendet"] and schritt[0] >= rec["schritte"]:
            raise Ende()
        if schritt[0] > rec["schritte"] + 5000:
            raise Ende()                        # läuft anders als bei der Aufnahme

    # Uhr ersetzen (wie tests/conftest.py)
    timing.ticks_ms = lambda: takt[0]
    timing.ticks_diff = lambda a, b: a - b
    timing.sleep_ms = warten
    timing.localtime = fake_machine.systemzeit

    fake_machine.reset()
    emu = fake_machine.attach_lcd(20, 4, 0x27)
    state.buttons.__init__()
    lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22, errors="print")
    lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
    echt_inject = state.buttons.inject

    # Ordner für Listen und SD-Karte
    listen = ARBEIT + "/listen"
    ordner_anlegen(listen)
    for name in setup["listen"]:
        with open(listen + "/" + name, "w") as f:
            f.write(setup["listen"][name])
    lists.set_folder(listen)
    if setup["sd_umleiten"]:
        from lcdlib import sd
        echt_sd = sd.init
        ohne_karte = setup["sd_umleiten"] == "ohne_karte"

        def sd_init(folder=None, **kw):
            if folder is None and ohne_karte:
                raise lcdlib.LCDError("SD-KARTE FEHLT")
            return echt_sd(folder=ARBEIT + "/sd")
        sd.init = sd_init

    # Ersatz für time und random in den Beispielen
    zeit = Modul()
    zeit.sleep = lambda s: timing.sleep_ms(int(s * 1000))
    zeit.sleep_ms = lambda ms: timing.sleep_ms(ms)
    zeit.ticks_ms = lambda: timing.ticks_ms()
    zeit.ticks_diff = lambda a, b: timing.ticks_diff(a, b)
    zeit.ticks_add = lambda a, b: a + b
    sys.modules["time"] = zeit
    zufall = Modul()
    werte = rec["zufall"]
    zpos = [0]

    def naechster(*a):
        v = werte[zpos[0]]
        zpos[0] += 1
        return v
    for n in ("randint", "choice", "random", "randrange", "uniform"):
        setattr(zufall, n, naechster)
    zufall.seed = lambda *a: None
    sys.modules["random"] = zufall

    takt[0] = setup["takt"]
    if setup["uhr"] is not False:
        fake_machine.attach_rtc(setup["rtc_chip"], tuple(setup["uhr"] or (2026, 12, 3, 14, 30, 0)))
    if setup["oleds"]:
        fake_machine.attach_oled(0x3C)
        fake_machine.attach_oled(0x3D)
    for nr in setup["adc"]:
        fake_machine.ADC.values[int(nr)] = setup["adc"][nr]
    pwm0 = len(fake_machine.PWM.log)

    pfad = WURZEL + "/" + rec["datei"]
    quelle = open(pfad).read()
    zaehlen[0] = True
    beendet = True
    try:
        exec(compile(quelle, pfad, "exec"), {"__name__": "__main__"})
    except Ende:
        beendet = False
    except Exception as e:                       # noqa: BLE001
        beendet = None
        import io
        s = io.StringIO()
        if hasattr(sys, "print_exception"):
            sys.print_exception(e, s)            # MicroPython
        else:
            import traceback
            traceback.print_exc(file=s)
        erg["fehler"] = s.getvalue()
    zaehlen[0] = False
    erg["beendet"] = beendet
    erg["schritte"] = schritt[0]
    erg["schirm"] = schirm()
    oleds = []
    for adr in sorted(fake_machine._I2CBase.devices):
        d = fake_machine._I2CBase.devices[adr]
        if isinstance(d, fake_machine.OLEDEmu):
            oleds.append(hexa(b"".join(d.ram)))
    erg["oleds"] = oleds
    erg["toene"] = [list(e) for e in fake_machine.PWM.log[pwm0:]]
    erg["ereignisse_rest"] = len(ereignisse) - pos[0]
    erg["zufall_rest"] = len(werte) - zpos[0]
    with open(ERGEBNIS, "w") as f:
        f.write(json.dumps(erg))


main()
