# Die Vorlagen in examples/einfach (26–32), examples/mittel und examples/schwer (60–66)
# wirklich ausführen: Tasten, Taster-Pins, Poti und Uhr werden simuliert.
# Programme mit Endlosschleife werden nach einer festen (simulierten) Zeit beendet.
import os
import runpy
import time

import pytest

import aufnahme
from lcdlib import state
from lcdlib.input.cursor import CHAR, NEXT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "examples")


class Ende(BaseException):
    """Simulierte Zeit ist um (Programm mit Endlosschleife)."""


def finden(name):
    for ordner, _, dateien in os.walk(EX):
        if name in dateien:
            return os.path.join(ordner, name)
    raise FileNotFoundError(name)


def druck(pin, ab, dauer=120):
    """Taster an `pin` ab `ab` ms (nach Programmstart) für `dauer` ms drücken."""
    return [(ab, ("pin", pin, 0)), (ab + dauer, ("pin", pin, 1))]


def sel(v, kind=CHAR):
    return aufnahme.Sel(v, kind)


def fertig():
    return [sel(None, NEXT), "ok"]


def tippe(text):
    """Text auf der Tastatur eingeben und mit --> bestätigen."""
    out = []
    for ch in text:
        out += [sel(ch), "ok"]
    return out + fertig()


def starten(rig, monkeypatch, name, keys=(), plan=(), ablauf=(), ende_ms=None, uhr=None,
            oleds=False, adc=None, rtc_chip="DS3231", ende_wenn_fertig=False):
    """Beispiel ausführen.
    keys:   Tastendrücke für Menüs/Fenster (rig.keys)
    plan:   [(ms, aktion)] – aktion ("pin", nr, pegel), ("key", name) oder Funktion
    ablauf: Schritte nacheinander: "Text" (warten, bis er auf dem LCD steht),
            ("druck", pin), ("halten", pin, ms), ("warte", ms), ("key", name),
            "ende" (Programm hier beenden) oder eine Funktion
    ende_ms: nach so vielen ms (simuliert) beenden
    ende_wenn_fertig: beenden, sobald keys und ablauf abgearbeitet sind"""
    from lcdlib.utils import timing
    from tools import fake_machine
    monkeypatch.setattr(time, "sleep", lambda s: timing.sleep_ms(int(s * 1000)))
    monkeypatch.setattr(time, "sleep_ms", lambda ms: timing.sleep_ms(ms), raising=False)
    monkeypatch.setattr(time, "ticks_ms", lambda: timing.ticks_ms(), raising=False)
    monkeypatch.setattr(time, "ticks_diff", lambda a, b: timing.ticks_diff(a, b),
                        raising=False)
    monkeypatch.setattr(time, "ticks_add", lambda a, b: a + b, raising=False)
    if uhr is not False:
        fake_machine.attach_rtc(rtc_chip, uhr or (2026, 12, 3, 14, 30, 0))
    geraete = []
    if oleds:
        geraete = [fake_machine.attach_oled(0x3C), fake_machine.attach_oled(0x3D)]
    for nr, wert in (adc or {}).items():
        fake_machine.ADC.set_value(nr, wert)
    rig.keys(*keys)
    start = rig.clock.t
    offen = sorted(plan, key=lambda e: e[0])
    schritte = list(ablauf)
    los = {"bis": None, "pin": None}

    def naechster_schritt(jetzt):
        while True:
            if los["bis"] is not None:
                if jetzt < los["bis"]:
                    return
                if los["pin"] is not None:
                    fake_machine.Pin.set_level(los["pin"], 1)
                los["bis"] = los["pin"] = None
                continue
            if not schritte:
                return
            s = schritte[0]
            if isinstance(s, str) and s != "ende":
                if s not in "\n".join(rig.screen()):
                    return
            elif s == "ende":
                schritte.pop(0)
                raise Ende()
            elif callable(s):
                s()
            elif s[0] in ("druck", "halten"):
                fake_machine.Pin.set_level(s[1], 0)
                los["pin"] = s[1]
                los["bis"] = jetzt + (s[2] if len(s) > 2 else 120)
            elif s[0] == "warte":
                los["bis"] = jetzt + s[1]
            elif s[0] == "key":
                state.buttons.inject(s[1])
            schritte.pop(0)

    def tick(ms):
        jetzt = rig.clock.t - start
        naechster_schritt(jetzt)
        if ende_wenn_fertig and not schritte and los["bis"] is None and not rig.script:
            raise Ende()
        while offen and offen[0][0] <= jetzt:
            _, a = offen.pop(0)
            if callable(a):
                a()
            elif a[0] == "pin":
                fake_machine.Pin.set_level(a[1], a[2])
            elif a[0] == "key":
                state.buttons.inject(a[1])
        if ende_ms is not None and jetzt >= ende_ms:
            raise Ende()

    rig.on_sleep = tick
    rig.max_steps = 400000
    pfad = finden(name)
    aufnahme.beginn(rig, pfad, dict(uhr=uhr, rtc_chip=rtc_chip, oleds=oleds))
    beendet = None
    try:
        runpy.run_path(pfad, run_name="__main__")
        beendet = True
    except Ende:
        beendet = False
    finally:
        aufnahme.ende(rig, beendet)
        rig.on_sleep = None
        from lcdlib import lists, oled, piezo, rtc, sound
        sound.deinit()
        piezo.ende()
        rtc.deinit()
        oled.deinit()
        lists.set_folder(None)
    assert not schritte, "Ablauf hängt bei {!r}:\n{}".format(schritte[0], rig.show())
    return beendet, geraete


@pytest.fixture(autouse=True)
def listen_ordner(tmp_path):
    from lcdlib import lists
    lists.set_folder(str(tmp_path / "listen"))
    yield
    lists.set_folder(None)


def toene(pin=4):
    """Alle Frequenzen, die an `pin` gespielt wurden (PWM-Protokoll)."""
    from tools import fake_machine
    return [f for (_, p, f, d) in fake_machine.PWM.log if p == pin and d]


# ------------------------------------------------------------------ einfach

def test_26_uhrzeit_konsole(rig, monkeypatch, capsys):
    beendet, _ = starten(rig, monkeypatch, "26_uhrzeit_konsole.py", ende_ms=3500,
                         uhr=(2026, 12, 3, 9, 5, 7))
    out = capsys.readouterr().out.split()
    assert not beendet
    assert out[:3] == ["09:05:07", "09:05:08", "09:05:09"]
    assert len(out) == len(set(out))                  # jede Sekunde nur einmal


def test_27_taster_konsole(rig, monkeypatch, capsys):
    plan = druck(27, 200) + druck(27, 600) + druck(27, 1000, dauer=400)
    starten(rig, monkeypatch, "27_taster_konsole.py", plan=plan, ende_ms=2000)
    out = capsys.readouterr().out
    assert out.count("Gedrückt!") == 3 and "3 mal" in out


def test_28_led_blinken(rig, monkeypatch, capsys):
    beendet, _ = starten(rig, monkeypatch, "28_led_blinken.py")
    out = capsys.readouterr().out
    assert beendet and "Blink 10" in out and "Fertig!" in out


def test_29_piezo_piep(rig, monkeypatch):
    beendet, _ = starten(rig, monkeypatch, "29_piezo_piep.py")
    f = toene(4)
    assert beendet and 2000 in f and 440 in f and len(f) >= 8


def test_30_lcd_zaehler(rig, monkeypatch):
    seen = []
    plan = [(t, lambda: seen.append(rig.screen()[2].strip())) for t in range(500, 11000, 1000)]
    beendet, _ = starten(rig, monkeypatch, "30_lcd_zaehler.py", plan=plan)
    assert beendet
    assert seen[:11] == [str(i) for i in range(11)]
    assert rig.screen()[2].strip() == "Fertig!"


def test_31_poti_konsole(rig, monkeypatch, capsys):
    starten(rig, monkeypatch, "31_poti_konsole.py", ende_ms=1200, adc={34: 65535})
    assert "Wert: 65535 = 100 %" in capsys.readouterr().out


def test_32_uhr_lcd(rig, monkeypatch):
    starten(rig, monkeypatch, "32_uhr_lcd.py", ende_ms=1500)
    s = [z.strip() for z in rig.screen()]
    assert s[0] == "Donnerstag" and s[1] == "03.12.2026" and s[2].startswith("14:30:0")


# ------------------------------------------------------------------ mittel
UP, DOWN, LEFT, RIGHT, OK = 32, 33, 25, 26, 27


def bild(rig, liste):
    return lambda: liste.append("\n".join(rig.screen()))


def test_40_taster_ton_lcd(rig, monkeypatch):
    from tools import fake_machine
    seen = []
    ablauf = ["MINI-KLAVIER", ("halten", LEFT, 300), ("halten", RIGHT, 200),
              ("warte", 100), bild(rig, seen), ("halten", OK, 300)]
    plan = [(150, bild(rig, seen)), (450, bild(rig, seen))]
    starten(rig, monkeypatch, "40_taster_ton_lcd.py", ablauf=ablauf, plan=plan,
            ende_wenn_fertig=True)
    f = toene(4)
    assert f[:3] == [262, 392, 330]
    assert "Note C (262 Hz)" in seen[0] and "Note G (392 Hz)" in seen[1]
    assert "Note" not in seen[2]                       # losgelassen = leer
    assert not fake_machine.PWM.sounding(4)            # am Ende still


def test_41_uhr_umschalten(rig, monkeypatch):
    ablauf = ["14:30:0", ("druck", OK), "DATUM", "DO 03.12.2026", ("druck", OK),
              "TEMPERATUR", "21.5", ("druck", OK), "UHRZEIT"]
    starten(rig, monkeypatch, "41_uhr_umschalten.py", ablauf=ablauf, ende_wenn_fertig=True)


def test_42_wecker(rig, monkeypatch):
    keys = ["up", "ok", "ok"]                          # 7 Uhr, Minute 0
    ablauf = ["Wecker: 07:00", "AUFSTEHEN!", ("warte", 1500), ("druck", OK)]
    beendet, _ = starten(rig, monkeypatch, "42_wecker.py", keys=keys, ablauf=ablauf,
                         uhr=(2026, 12, 3, 6, 59, 50))
    assert beendet and "Guten Morgen!" in rig.show()
    assert toene(4).count(2500) >= 4                  # piezo.alarm piept mit 2500 Hz


def test_43_stoppuhr(rig, monkeypatch):
    seen = []
    ablauf = ["STOPPUHR", ("druck", OK), ("warte", 3000), ("druck", OK), ("warte", 300),
              bild(rig, seen), ("druck", LEFT), ("warte", 300), bild(rig, seen)]
    starten(rig, monkeypatch, "43_stoppuhr.py", ablauf=ablauf, ende_wenn_fertig=True)
    assert "00:03," in seen[0] and "angehalten" in seen[0]
    assert "00:00,0" in seen[1]


def test_44_kuechentimer(rig, monkeypatch):
    keys = ["down", "down", "down", "ok", "up", "up", "ok"]   # 0 min 10 s
    seen = []
    plan = [(t, bild(rig, seen)) for t in range(0, 20000, 500)]
    beendet, _ = starten(rig, monkeypatch, "44_kuechentimer.py", keys=keys, plan=plan)
    assert beendet
    assert any("00:05" in b for b in seen)
    assert "FERTIG!" in rig.show() and 1047 in toene(4)


def test_44_kuechentimer_abbrechen(rig, monkeypatch):
    keys = ["ok", "ok"]                                       # 3 min
    ablauf = ["KÜCHENTIMER", ("warte", 2000), ("druck", OK), "Abgebrochen"]
    beendet, _ = starten(rig, monkeypatch, "44_kuechentimer.py", keys=keys, ablauf=ablauf)
    assert beendet and 1047 not in toene(4)


def test_45_besucherzaehler(rig, monkeypatch, tmp_path):
    import lcdlib
    ablauf = ["BESUCHER", ("druck", OK), ("warte", 100), ("druck", OK), ("warte", 100),
              ("druck", OK), "Letzter: 14:30", ("halten", LEFT, 2300), "Wirklich",
              ("key", "left"), ("key", "ok"), ("warte", 300)]
    zahl = []
    ablauf.append(lambda: zahl.append(rig.screen()[1].strip()))
    starten(rig, monkeypatch, "45_besucherzaehler.py", ablauf=ablauf, ende_wenn_fertig=True)
    assert zahl == ["0"]
    from lcdlib import lists
    lists.set_folder(str(tmp_path / "listen"))
    assert len(lcdlib.Liste("Besucher")) == 0


def test_45_besucher_bleiben_gespeichert(rig, monkeypatch, tmp_path):
    import lcdlib
    ablauf = ["BESUCHER", ("druck", OK), ("warte", 100), ("druck", OK), ("warte", 300)]
    starten(rig, monkeypatch, "45_besucherzaehler.py", ablauf=ablauf, ende_wenn_fertig=True)
    from lcdlib import lists
    lists.set_folder(str(tmp_path / "listen"))
    werte = lcdlib.Liste("Besucher").values()
    assert len(werte) == 2 and str(werte[0]).startswith("14:30")


def test_46_wuerfel(rig, monkeypatch):
    import random
    random.seed(3)
    ablauf = ["OK = würfeln", ("druck", OK), ("warte", 2000)]
    starten(rig, monkeypatch, "46_wuerfel.py", ablauf=ablauf, ende_wenn_fertig=True)
    zahl = int(rig.screen()[1].split("=")[1])
    assert 1 <= zahl <= 6
    augen = "".join(z[3:6] for z in rig.screen()[:3])
    assert augen.count("o") == zahl
    assert 1500 in toene(4)


def test_47_quiz(rig, monkeypatch):
    seen = []
    keys = ["down", "ok", ("wait", 1500),          # 7  richtig
            "ok", ("wait", 1500),                  # Berlin richtig
            "ok", ("wait", 2500),                  # 6  falsch
            "down", "ok", ("wait", 1500),          # 100 °C richtig
            bild(rig, seen), "ok"]
    beendet, _ = starten(rig, monkeypatch, "47_quiz.py", keys=keys)
    assert beendet and "3 von 4" in seen[0]
    assert 200 in toene(4)                          # Fehlerton


def test_48_zahlenschloss(rig, monkeypatch):
    from tools import fake_machine
    offen = []
    keys = tippe("1234") + [lambda: offen.append(fake_machine.Pin._levels[16]),
                            ("wait", 3500)]
    for _ in range(3):
        keys += tippe("0000") + [("wait", 2500)]
    ablauf = ["GESPERRT", "noch 10 s", ("warte", 5000), "noch 5 s", "PIN EINGEBEN"]
    starten(rig, monkeypatch, "48_zahlenschloss.py", keys=keys, ablauf=ablauf,
            ende_wenn_fertig=True)
    assert offen == [1]
    assert fake_machine.Pin._levels[16] == 0        # wieder zu


def test_49_menue_steuerung(rig, monkeypatch):
    from tools import fake_machine
    duty = []

    def led():
        duty.append(fake_machine.PWM.active[16].duty_u16())

    keys = ["ok", led, "down", "right", led, "down", "down", "down", "ok",
            ("wait", 500), "up", "up", "up", "up", "left", led]
    starten(rig, monkeypatch, "49_menue_steuerung.py", keys=keys, ende_wenn_fertig=True)
    assert duty == [65535 * 50 // 100, 65535 * 60 // 100, 0]
    assert 1000 in toene(4)


def test_50_thermometer(rig, monkeypatch):
    ablauf = ["21.5°C", "Min:  21.5", "Max:  21.5", ("druck", LEFT), ("warte", 1500)]
    starten(rig, monkeypatch, "50_thermometer.py", ablauf=ablauf, ende_wenn_fertig=True)


def test_51_poti_ton(rig, monkeypatch):
    from tools import fake_machine
    ablauf = ["2000 Hz", ("druck", OK), ("warte", 300),
              lambda: fake_machine.ADC.set_value(34, 0), "200 Hz", ("warte", 300),
              ("druck", OK), ("warte", 300)]
    starten(rig, monkeypatch, "51_poti_ton.py", ablauf=ablauf, adc={34: 65535},
            ende_wenn_fertig=True)
    f = toene(4)
    assert 2000 in f and 200 in f
    assert not fake_machine.PWM.sounding(4)


def test_52_ampel(rig, monkeypatch):
    from tools import fake_machine
    farben = []

    def ampel():
        lv = fake_machine.Pin._levels
        farben.append((lv[16], lv[17], lv[18]))

    ablauf = ["Taster drücken!", ampel, ("druck", OK), "Autos: GELB", ampel,
              "Fußgänger: GRÜN", ampel, "ROT-GELB", ampel, "Autos: GRÜN", ampel,
              "Taster drücken!"]
    starten(rig, monkeypatch, "52_ampel.py", ablauf=ablauf, ende_wenn_fertig=True)
    assert farben == [(0, 0, 1), (0, 1, 0), (1, 0, 0), (1, 1, 0), (0, 0, 1)]
    assert toene(4).count(1200) == 8


def test_53_oled_uhr(rig, monkeypatch, capsys):
    from tools import fake_machine
    bilder = []
    plan = [(2000, lambda: bilder.extend(
        fake_machine._I2CBase.devices[a].rows() for a in (0x3C, 0x3D)))]
    starten(rig, monkeypatch, "53_oled_uhr.py", ende_ms=2500, oleds=True, plan=plan)
    assert "FEHLER" not in capsys.readouterr().out
    gross = bilder[0][16:32] + bilder[1][16:32]               # Zeile 1 bei size=2
    assert sum(z.count("#") for z in gross) > 300             # große Uhrzeit


def test_54_oled_gesicht(rig, monkeypatch, capsys):
    ablauf = [("warte", 200), ("druck", UP), ("warte", 3000), ("druck", DOWN),
              ("warte", 4000), ("druck", OK), ("warte", 3000)]
    _, oleds = starten(rig, monkeypatch, "54_oled_gesicht.py", ablauf=ablauf, oleds=True,
                       ende_wenn_fertig=True)
    assert "FEHLER" not in capsys.readouterr().out
    assert oleds[0].data_bytes > 3 * 1024


def test_55_metronom(rig, monkeypatch):
    seen = []
    ablauf = ["100 pro Minute", ("druck", OK), ("warte", 2500), ("druck", OK),
              ("warte", 100), ("halten", UP, 1500), ("warte", 100), bild(rig, seen)]
    starten(rig, monkeypatch, "55_metronom.py", ablauf=ablauf, ende_wenn_fertig=True)
    f = toene(4)
    assert f.count(2000) == 1 and f.count(1000) == 3          # 4 Schläge in 2,5 s
    tempo = int(seen[0].split("\n")[1].split()[0])
    assert 110 < tempo < 140                                  # Halten zählt schnell


def test_56_messwerte_liste(rig, monkeypatch, tmp_path):
    import lcdlib
    seen = []
    beendet, _ = starten(rig, monkeypatch, "56_messwerte_liste.py", adc={34: 32768},
                         keys=[bild(rig, seen), "ok"])
    assert beendet
    assert "ERGEBNIS" in seen[0] and "Mittel" in seen[0] and "50" in seen[0]
    from lcdlib import lists
    lists.set_folder(str(tmp_path / "listen"))
    assert lcdlib.Liste("Messung").values() == [50] * 10


def test_57_lauftext(rig, monkeypatch):
    keys = tippe("HALLO") + ["right", "ok"]
    beendet, _ = starten(rig, monkeypatch, "57_lauftext.py", keys=keys)
    assert beendet and "Tschüss!" in rig.show()


def test_58_jukebox(rig, monkeypatch):
    keys = ["down", "ok", ("wait", 3000), "down", "down", "down", "ok", ("wait", 300)]
    starten(rig, monkeypatch, "58_jukebox.py", keys=keys, ende_wenn_fertig=True)
    f = toene(4)
    assert 262 in f and 392 in f                     # Entchen: C4 und G4


def test_59_nachtlicht(rig, monkeypatch):
    from tools import fake_machine
    led = []
    ablauf = ["Licht:     50 %", lambda: led.append(fake_machine.Pin._levels[16]),
              lambda: fake_machine.ADC.set_value(34, 6553), "Licht:      9 %", "LED AN",
              lambda: led.append(fake_machine.Pin._levels[16]),
              ("druck", DOWN), ("warte", 100), ("druck", DOWN), "Schwelle:  20 %",
              ("druck", DOWN), ("warte", 100), ("druck", DOWN), "Schwelle:  10 %",
              ("druck", DOWN), "LED aus", lambda: led.append(fake_machine.Pin._levels[16])]
    starten(rig, monkeypatch, "59_nachtlicht.py", ablauf=ablauf, adc={34: 32768},
            ende_wenn_fertig=True)
    assert led == [0, 1, 0]


# ------------------------------------------------------------------ schwer

def tasten(*namen):
    """Tasten nacheinander (mit kurzer Pause) einspeisen – für den Ablauf."""
    out = []
    for n in namen:
        out += [("key", n), ("warte", 60)]
    return out


def liste(tmp_path, name):
    import lcdlib
    from lcdlib import lists
    lists.set_folder(str(tmp_path / "listen"))
    return lcdlib.Liste(name).values()


def test_60_wecker_komplett(rig, monkeypatch, tmp_path):
    ablauf = (["Wecker aus", ("druck", OK), "EINSTELLUNGEN"]
              + tasten("ok", "down", "down", "down", "down", "down", "ok")
              + ["Wecker 07:00", "AUFSTEHEN!", ("halten", DOWN, 1500),
                 "Schlummern bis 07:05", "AUFSTEHEN!", ("halten", OK, 1500),
                 "Wecker 07:00", ("warte", 500)])
    starten(rig, monkeypatch, "60_wecker_komplett.py", ablauf=ablauf,
            uhr=(2026, 12, 3, 6, 59, 30), ende_wenn_fertig=True)
    assert toene(4).count(2500) >= 4
    assert liste(tmp_path, "Wecker") == [1, 7, 0]


def test_60_wecker_laedt_einstellungen(rig, monkeypatch, tmp_path):
    import lcdlib
    w = lcdlib.Liste("Wecker")
    w.add(1)
    w.add(6)
    w.add(45)
    starten(rig, monkeypatch, "60_wecker_komplett.py", ablauf=["Wecker 06:45"],
            ende_wenn_fertig=True)


def test_61_merkspiel(rig, monkeypatch, tmp_path):
    import itertools
    import random
    folge = itertools.cycle(["up", "right", "down", "left"])
    monkeypatch.setattr(random, "choice", lambda seq: next(folge))
    seen = []
    ablauf = ["RUNDE 1", "Jetzt du!", ("druck", UP),
              "RUNDE 2", "Jetzt du!", ("druck", UP), ("warte", 700), ("druck", RIGHT),
              "RUNDE 3", "Jetzt du!", ("druck", LEFT),          # falsch (richtig: UP)
              "NEUER REKORD!", bild(rig, seen), "Rekord: 2 Runden"]
    starten(rig, monkeypatch, "61_merkspiel.py", keys=["ok"], ablauf=ablauf,
            ende_wenn_fertig=True)
    assert "2 Runden" in seen[0]
    f = toene(4)
    assert f[:3] == [523, 523, 523] and 988 in f
    assert liste(tmp_path, "Merkspiel-Rekord") == [2]


def test_61_merkspiel_zu_langsam(rig, monkeypatch):
    ablauf = ["RUNDE 1", "Jetzt du!", ("warte", 5500), "Vorbei!", "0 Runden"]
    starten(rig, monkeypatch, "61_merkspiel.py", keys=["ok"], ablauf=ablauf,
            ende_wenn_fertig=True)


def test_62_datenlogger(rig, monkeypatch, tmp_path):
    from lcdlib import sd
    sd.deinit()
    echt = sd.init
    monkeypatch.setattr(sd, "init", lambda **kw: echt(folder=str(tmp_path / "sd")))
    seen = []
    ablauf = (["DATENLOGGER"] + tasten("down", "down", *(["left"] * 7)) + ["Anzahl           3"]
              + tasten("up", "up", "ok") + ["3 Werte", "DATENLOGGER"]
              + tasten("down", "down", "down", "ok") + ["Wert:  50 %", bild(rig, seen)]
              + tasten("left") + ["DATENLOGGER"] + tasten("down", "ok")
              + ["Datum", bild(rig, seen)] + tasten("ok") + ["DATENLOGGER"]
              + tasten("down", "ok") + ["Alle Daten"] + tasten("left", "ok")
              + ["Gelöscht", "DATENLOGGER"])
    try:
        starten(rig, monkeypatch, "62_datenlogger.py", ablauf=ablauf, adc={34: 32768},
                ende_wenn_fertig=True)
    finally:
        monkeypatch.setattr(sd, "init", echt)
    assert "Wert:  50 %" in seen[0] and "14:3" in seen[0]
    assert "Datum;Uhrzeit;Wert" in seen[1] and seen[1].count(".2026;") == 3
    assert not os.path.exists(str(tmp_path / "sd" / "messwerte.csv"))   # gelöscht
    sd.deinit()


def test_62_datenlogger_csv(rig, monkeypatch, tmp_path):
    from lcdlib import sd
    sd.deinit()
    echt = sd.init
    monkeypatch.setattr(sd, "init", lambda **kw: echt(folder=str(tmp_path / "sd")))
    keys = ["down", "down"] + ["left"] * 7 + ["up", "up", "ok", ("wait", 2500)]
    try:
        starten(rig, monkeypatch, "62_datenlogger.py", keys=keys, adc={34: 65535},
                ende_wenn_fertig=True)
    finally:
        monkeypatch.setattr(sd, "init", echt)
    zeilen = open(str(tmp_path / "sd" / "messwerte.csv"), encoding="utf-8").read().split("\n")
    zeilen = [z for z in zeilen if z.strip()]
    assert "Wert" in zeilen[0] and "Datum" in zeilen[0]
    assert len(zeilen) == 4 and all(z.endswith("100") for z in zeilen[1:])
    assert zeilen[1].startswith("03.12.2026;14:30:") and zeilen[1].endswith(";100")
    sd.deinit()


def test_63_haustier(rig, monkeypatch, capsys):
    seen = []

    def wert(zeile):
        return int(rig.screen()[zeile].split()[-1])

    ablauf = ["↑Essen", ("druck", UP), ("warte", 1500), lambda: seen.append(wert(0)),
              ("druck", RIGHT), ("warte", 3000), lambda: seen.append(wert(1)),
              ("druck", DOWN), ("warte", 6000), lambda: seen.append(wert(2)),
              ("warte", 70000), lambda: seen.append(wert(0))]
    starten(rig, monkeypatch, "63_haustier.py", ablauf=ablauf, oleds=True,
            ende_wenn_fertig=True)
    assert "FEHLER" not in capsys.readouterr().out
    assert seen[0] >= 95 and seen[1] >= 95 and seen[2] >= 95 and seen[3] == 0
    assert 300 in toene(4)                                 # weint, weil hungrig


def test_64_rundenzeiten(rig, monkeypatch, tmp_path):
    seen = []
    ablauf = ["BEREIT", ("druck", OK), ("warte", 3000), ("druck", OK), ("warte", 2000),
              ("druck", OK), ("warte", 500), ("druck", LEFT), "2 Runden", ("druck", RIGHT),
              "RUNDEN", bild(rig, seen), ("key", "left"), ("warte", 100), "2 Runden"]
    starten(rig, monkeypatch, "64_rundenzeiten.py", ablauf=ablauf, ende_wenn_fertig=True)
    assert " 1: 00:03," in seen[0] and " 2: 00:02," in seen[0]
    zeile2 = [z for z in seen[0].split("\n") if " 2: " in z][0]
    assert zeile2.rstrip().endswith("*")                    # beste Runde markiert
    best = liste(tmp_path, "Beste Runde")
    assert len(best) == 2 and 3000 <= best[0] <= 3300 and 2000 <= best[1] <= 2300


def test_65_zahlenraten(rig, monkeypatch, tmp_path):
    import random
    monkeypatch.setattr(random, "randint", lambda a, b: 42)
    seen = []
    keys = (["down", "ok"] + tippe("50") + [("wait", 2000)] + tippe("30")
            + [("wait", 2000)] + tippe("42") + [bild(rig, seen), "ok", "right", "ok"])
    beendet, _ = starten(rig, monkeypatch, "65_zahlenraten.py", keys=keys)
    assert beendet and "Tschüss!" in rig.show()
    assert "Richtig! 42" in seen[0] and "3 Versuche" in seen[0]
    assert "NEUER REKORD" in seen[0]
    f = toene(4)
    assert 1200 in f and 400 in f
    assert liste(tmp_path, "Raten Mittel") == [3]


def test_65_zahlenraten_aufgeben(rig, monkeypatch):
    import random
    monkeypatch.setattr(random, "randint", lambda a, b: 7)
    seen = []
    keys = ["ok", sel(None, "prev"), "ok", "left", "ok", ("wait", 200), bild(rig, seen),
            "ok", "right", "ok"]
    beendet, _ = starten(rig, monkeypatch, "65_zahlenraten.py", keys=keys)
    assert beendet and "Die Zahl war" in seen[0] and "7" in seen[0]


def test_66_lerntimer(rig, monkeypatch, capsys):
    seen = []
    keys = ["down", "left", "left", "left", "left", "down", "left", "left", "left", "left",
            "down", "left", "left", "up", "up", "up", "ok"]
    ablauf = ["LERNEN 1/2", ("warte", 1000), ("druck", OK), ("warte", 3000),
              bild(rig, seen), ("warte", 3000), bild(rig, seen), ("druck", OK),
              "PAUSE", "LERNEN 2/2", "Alles geschafft!", ("warte", 3500)]
    protokoll = []
    plan = [(t, (lambda t=t: protokoll.append((t, rig.screen()[0].strip()))))
            for t in range(0, 680000, 10000)]
    starten(rig, monkeypatch, "66_lerntimer.py", keys=keys, ablauf=ablauf, oleds=True,
            ende_wenn_fertig=True, plan=plan)
    assert "PAUSE" in seen[0] and seen[0].split("\n")[1] == seen[1].split("\n")[1]
    assert "04:5" in seen[0]
    f = toene(4)
    enden = [i for i in range(len(f)) if f[i] == 784 and (i == 0 or f[i - 1] != 784)]
    assert len(enden) == 3                                  # dreimal Abschnitt fertig
    assert "LERNEN 1/2" not in [z for _, z in protokoll[-3:]]   # nicht neu gestartet
    assert "FEHLER" not in capsys.readouterr().out


# ------------------------------------------------- ältere Beispiele ohne Test

def test_03_tasten(rig, monkeypatch):
    ablauf = ["WERT:", ("druck", UP), ("warte", 100), ("druck", UP), ("warte", 100),
              ("druck", UP), "WERT:     3", ("druck", DOWN), "WERT:     2",
              ("druck", LEFT), "WERT:     0", ("halten", OK, 1700)]
    beendet, _ = starten(rig, monkeypatch, "03_tasten.py", ablauf=ablauf)
    assert beendet and "ENDE" in rig.show()


def test_11_wlan_transfer(rig, monkeypatch):
    import sys
    import types
    from tools import fake_network
    monkeypatch.setitem(sys.modules, "network", fake_network)
    ntp = types.ModuleType("ntptime")
    ntp.settime = lambda: None
    monkeypatch.setitem(sys.modules, "ntptime", ntp)
    fake_network.reset()
    from lcdlib.transfer import wifi
    wifi._wlan[0] = None
    import threading
    from pc import receiver
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    import tempfile
    tmp = tempfile.mkdtemp()
    cfg = dict(receiver.DEFAULTS)
    cfg.update(host="127.0.0.1", port=port, file=os.path.join(tmp, "messdaten.csv"),
               columns=["Datum", "Uhrzeit", "Temperatur", "Luftfeuchtigkeit", "Spannung"])
    stop, ready = threading.Event(), threading.Event()
    t = threading.Thread(target=receiver.serve, args=(cfg, stop, ready, False), daemon=True)
    t.start()
    ready.wait(5)
    import lcdlib.transfer as transfer
    echt = transfer.configure
    monkeypatch.setattr(transfer, "configure",
                        lambda ip=None, port_=None, **kw: echt(ip="127.0.0.1", port=port))
    try:
        ablauf = ["SENDE ALLE 10 S", ("druck", OK), ("warte", 11000), "LETZTES: OK"]
        starten(rig, monkeypatch, "11_wlan_transfer.py", ablauf=ablauf,
                ende_wenn_fertig=True)
    finally:
        stop.set()
        t.join(3)
        wifi._wlan[0] = None
        fake_network.reset()
    import csv
    with open(cfg["file"], encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f, delimiter=";"))
    assert len(rows) >= 4                       # Kopf + einmal + OK-Taste + automatisch
    assert rows[1][2:4] == ["22,5", "48"]
    assert rows[-1][2:] == ["22,5", "48", "3,71"]


def test_13_komplett_app(rig, monkeypatch, tmp_path):
    import lcdlib
    from lcdlib import sd
    sd.deinit()
    echt = sd.init

    def ohne_karte(folder=None, **kw):
        if folder is None:
            raise lcdlib.LCDError("SD-KARTE FEHLT")         # wie ohne Karte
        return echt(folder=str(tmp_path / "daten"))

    monkeypatch.setattr(sd, "init", ohne_karte)
    seen = []
    ablauf = (["STATION 1"] + tasten("ok") + ["TEMP:", bild(rig, seen)] + tasten("ok")
              + ["GESPEICHERT"] + [("warte", 1500)] + tasten("left") + ["STATION 1"]
              + tasten("down", "down", "ok") + ["Datum", bild(rig, seen)] + tasten("ok")
              + ["STATION 1"] + tasten("down", "down", "ok") + ["KEINE SD-KARTE"])
    try:
        starten(rig, monkeypatch, "13_komplett_app.py", ablauf=ablauf, ende_wenn_fertig=True)
    finally:
        monkeypatch.setattr(sd, "init", echt)
        sd.deinit()
    assert "FEUCHTE:" in seen[0] and "Datum;Uhrzeit;Temper" in seen[1]
