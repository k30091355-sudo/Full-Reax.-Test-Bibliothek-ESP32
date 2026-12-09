# Alle Beispielprogramme mit simulierten Tastendrücken ausführen
import os
import runpy
import time

import pytest

from lcdlib import state
from lcdlib.input.cursor import CHAR, NEXT

EX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples")
FOLDERS = ("einfach", "mittel", "schwer", os.path.join("einfach", "ton"))


def path(name):
    """Beispiel in examples/einfach, mittel, schwer oder einfach/ton finden."""
    for folder in FOLDERS:
        p = os.path.join(EX, folder, name)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)


def sel(v, kind=CHAR):
    return lambda: state.nav.current().cursor.select(v, kind)


def finish():
    return [sel(None, NEXT), "ok"]


SCRIPTS = {
    "00_i2c_scanner.py": [],
    "01_hallo_welt.py": [],
    "02_lcd_befehle.py": [],
    "04_menue.py": ["ok", "ok", "ok", "left", "down", "ok", "ok", "down", "down", "ok",
                    ("wait", 2500), "down", "ok"],
    "05_tastatur.py": [sel("M"), "ok", sel("A"), "ok", sel("X"), "ok"] + finish()
                      + ["ok"] + finish(),
    "06_zahlen.py": [sel("1"), "ok", sel("2"), "ok"] + finish()
                    + [sel("5"), "ok"] + finish()
                    + [sel("0"), "ok", sel("8"), "ok", sel("1"), "ok", sel("5"), "ok"] + finish(),
    "07_formular.py": [sel("A"), "ok"] + finish() + [sel("9"), "ok"] + finish()
                      + ["down", "ok", "ok", "ok"],
    "08_seiten.py": ["up", "up", "right", ("wait", 1200), "right", "ok"],
    "09_widgets.py": [("wait", 1600), "ok", ("wait", 3000), "right", "ok", "right", "ok",
                      "up", "ok", "ok"],
    "10_eigene_zeichen.py": [],
    "14_umstieg_andere_bibliotheken.py": [],
    "15_einstellungen.py": ["ok", "down", "right", "down", "right", "right",
                            "down", "down", "ok"],
    "18_uhr_einfach.py": [],
    "19_ton_ohne_lcd.py": [],
    "1_piep.py": [],
    "2_an_und_aus.py": [],
    "3_tief_und_hoch.py": [],
    "4_tonleiter.py": [],
    "5_sirene.py": [],
    "6_melodie.py": [],
    "22_oled_text.py": [],
    "23_oled_emojis.py": [],
    "24_oled_lauftext.py": [],
    "20_abspann.py": [("wait", 9000)],
    "16_ton.py": [("wait", 1000), "ok", ("wait", 500), "down", "ok", ("wait", 3000),
                  "down", "ok", ("wait", 2000), "down", "ok", ("wait", 8000),
                  "down", "left", "left", "down", "ok", ("wait", 300), "ok",
                  "down", "ok", "down", "ok", ("wait", 1000)],
}


@pytest.mark.parametrize("name", sorted(SCRIPTS))
def test_example_runs(name, rig, monkeypatch, capsys):
    from lcdlib.utils import timing
    monkeypatch.setattr(time, "sleep", lambda s: timing.sleep_ms(int(s * 1000)))
    # Beispiele rufen init() mit Standardwerten auf – Emulator ist 20x4 an 0x27
    rig.keys(*SCRIPTS[name])
    from tools import fake_machine
    if "uhr" in name:
        fake_machine.attach_rtc("DS3231", (2026, 12, 3, 14, 30, 0))
    oleds = []
    if "oled" in name:
        oleds = [fake_machine.attach_oled(0x3C), fake_machine.attach_oled(0x3D)]
    try:
        runpy.run_path(path(name), run_name="__main__")
    finally:
        from lcdlib import oled, rtc, sound
        sound.deinit()
        rtc.deinit()
        oled.deinit()
    if oleds:
        assert "OLED-FEHLER" not in capsys.readouterr().out
        assert any(e.data_bytes > 2048 for e in oleds)          # es wurde gezeichnet
    assert rig.script == [] or all(isinstance(x, tuple) for x in rig.script), rig.script


def test_example_12_sd(rig, monkeypatch, tmp_path):
    from lcdlib import sd
    sd.deinit()
    real_init = sd.init
    monkeypatch.setattr(sd, "init", lambda **kw: real_init(folder=str(tmp_path / "sd")))
    rig.keys("ok", "down", "ok", "ok", sel("A"), "ok", "ok")
    rig.keys(*finish())
    rig.keys(("wait", 2500))
    try:
        runpy.run_path(path("12_sd_karte.py"), run_name="__main__")
    finally:
        monkeypatch.setattr(sd, "init", real_init)
    assert sd.exists("AA.csv") or sd.exists("A.csv")
    sd.deinit()


def test_examples_compile():
    names = []
    for folder in FOLDERS:
        for f in os.listdir(os.path.join(EX, folder)):
            if f.endswith(".py"):
                names.append(f)
                compile(open(os.path.join(EX, folder, f), encoding="utf-8").read(), f, "exec")
    assert len(names) == len(set(names))                 # keine doppelten Namen
    assert not [f for f in os.listdir(EX) if f.endswith(".py")]   # alle einsortiert


def test_example_21_reaktionstest(rig, monkeypatch):
    """Reaktionstest: ein Frühstart, dann ein gültiger Versuch, dann Ende."""
    from lcdlib.utils import timing
    from tools import fake_machine
    monkeypatch.setattr(time, "ticks_ms", lambda: timing.ticks_ms(), raising=False)
    monkeypatch.setattr(time, "ticks_diff", lambda a, b: timing.ticks_diff(a, b), raising=False)
    monkeypatch.setattr(time, "sleep_ms", lambda ms: timing.sleep_ms(ms), raising=False)
    led = fake_machine.Pin(16, fake_machine.Pin.OUT)
    shots = []
    trace = []
    plan = {"frueh": True, "druck_ab": None}
    orig = rig.fake_sleep

    def sleep(ms):
        orig(ms)
        screen = rig.screen()
        if "Warte..." in screen[1] and plan["frueh"]:
            plan["frueh"] = False
            fake_machine.Pin._levels[27] = 0              # zu früh drücken
        elif "Zu früh!" in "".join(screen):
            fake_machine.Pin._levels[27] = 1
        elif "JETZT!" in screen[1] and led.value() == 1:
            if plan["druck_ab"] is None:
                plan["druck_ab"] = rig.clock.t + 250      # nach 250 ms drücken
            elif rig.clock.t >= plan["druck_ab"]:
                fake_machine.Pin._levels[27] = 0
        elif fake_machine.Pin._levels.get(27) == 0 and led.value() == 0 and plan["druck_ab"]:
            fake_machine.Pin._levels[27] = 1
        if not trace or trace[-1] != screen:
            trace.append(screen)
        if "Bestzeit" in screen[1]:
            shots.append(screen)

    monkeypatch.setattr(timing, "sleep_ms", sleep)
    rig.keys(("wait", 300), "ok", ("wait", 3000), "ok",                # Frühstart -> Nochmal: Ja
             ("wait", 300), "ok", ("wait", 9000), "down", "ok")              # -> Ende
    runpy.run_path(path("21_reaktionstest.py"), run_name="__main__")
    assert shots, "\n".join("|".join(t) for t in trace)
    zeit = int(shots[0][0].split()[1])
    assert 240 <= zeit <= 300
    assert "Tschüss" in rig.screen()[1]


def test_example_25_oled_stimmung(rig, monkeypatch, capsys):
    """LCD-Menü + zwei OLEDs: Frühstart -> wütend, schnell -> lachen + Pokal, Bestzeit -> Krone."""
    from lcdlib import oled
    from lcdlib.utils import timing
    from tools import fake_machine
    monkeypatch.setattr(time, "ticks_ms", lambda: timing.ticks_ms(), raising=False)
    monkeypatch.setattr(time, "ticks_diff", lambda a, b: timing.ticks_diff(a, b), raising=False)
    monkeypatch.setattr(time, "sleep_ms", lambda ms: timing.sleep_ms(ms), raising=False)
    import random
    monkeypatch.setattr(random, "randint", lambda lo, hi: 2000)     # immer 2 s warten
    a, b = fake_machine.attach_oled(0x3C), fake_machine.attach_oled(0x3D)
    shown, texts = [], []
    orig_emoji, orig_scroll = oled.emoji, oled.scroll_text
    monkeypatch.setattr(oled, "emoji", lambda n, *x, **k: (shown.append(n), orig_emoji(n, *x, **k))[1])
    monkeypatch.setattr(oled, "scroll_text", lambda t, *x, **k: (texts.append(t), orig_scroll(t, *x, **k))[1])
    rig.keys("ok", "ok",                                    # Start, sofort OK = zu früh
             "ok", ("wait", 2000), ("wait", 200), "ok",     # Start, 2 s, nach 200 ms OK
             "down", "ok", ("wait", 2500), "ok", "down", "ok")  # Bestzeit, Beenden
    try:
        runpy.run_path(path("25_oled_stimmung.py"), run_name="__main__")
    finally:
        oled.deinit()
    assert shown[:3] == ["glücklich", "mittel", "wütend"], shown
    assert "überrascht" in shown and "lachen" in shown and shown[-2:] == ["krone", "schlafen"], shown
    assert len(texts) == 1 and texts[0].startswith("Neue Bestzeit {pokal}")
    assert "OLED-FEHLER" not in capsys.readouterr().out
    assert a.data_bytes > 2048 and b.data_bytes > 2048


def test_example_17_uhr(rig, monkeypatch):
    """Eigene Hauptschleife: Tasten außerhalb von Menüs selbst einspeisen."""
    from lcdlib import rtc
    from lcdlib.utils import timing
    from tools import fake_machine
    chip = fake_machine.attach_rtc("DS3231", lost_power=True)
    outer = [(3000, "ok"), (20000, "left")]          # (ab ms, Taste) in der Uhr-Schleife
    t0 = rig.clock.t
    seen = []

    def sleep(ms):
        rig.fake_sleep(ms)
        if outer and not state.nav.running and rig.clock.t - t0 >= outer[0][0]:
            seen.append(rig.screen())
            state.buttons.inject(outer.pop(0)[1])

    monkeypatch.setattr(timing, "sleep_ms", sleep)
    monkeypatch.setattr(timing, "localtime", lambda: (2000, 1, 1, 0, 0, 0))   # ESP32 ohne Zeit
    # Uhr stellen (Modul neu): Tag +1, dann bis zum Ende OK; danach Menü -> STELLEN -> ←
    rig.keys(("wait", 1500), "up", "ok", "ok", "ok", "ok", "ok",
             ("wait", 3000), "ok", "left", "down", "down", "ok")
    try:
        runpy.run_path(path("17_uhr.py"), run_name="__main__")
    finally:
        rtc.deinit()
    assert outer == [] and rig.script == []
    assert seen[0][0].startswith("FREITAG")
    assert seen[0][1].strip() == "02.01.2026"
    assert seen[0][3].endswith("21.5°C     OK=MENÜ")
    assert chip.current().date().isoformat() == "2026-01-02"


TON_ORDNER = os.path.join(EX, "einfach", "ton")


def test_ton_beispiele_ohne_lcd_und_ganz_einfach():
    """Die einfachen Ton-Beispiele: kein LCD, nur tone/noTone, kurz."""
    for f in sorted(os.listdir(TON_ORDNER)):
        if not f.endswith(".py"):
            continue
        text = open(os.path.join(TON_ORDNER, f), encoding="utf-8").read()
        code = [z for z in text.splitlines() if z.strip() and not z.strip().startswith("#")]
        assert "lcdlib.init" not in text and "import lcdlib\n" not in text, f
        assert "sound." not in text, f
        assert len(code) <= 30, (f, len(code))
        assert "def " not in text, f                      # keine eigenen Funktionen


def _toene(pin=4):
    from tools import fake_machine
    return [(f, d) for _, p, f, d in fake_machine.PWM.log if p == pin]


@pytest.mark.parametrize("name, frequenzen", [
    ("1_piep.py", [1000]),
    ("2_an_und_aus.py", [440]),
    ("3_tief_und_hoch.py", [200, 2000]),
    ("4_tonleiter.py", [262, 294, 330, 349, 392, 440, 494, 523]),
    ("5_sirene.py", [600, 800]),
    ("6_melodie.py", [262, 294, 330, 349, 392, 440]),
])
def test_ton_beispiele_spielen_die_richtigen_toene(name, frequenzen, rig, monkeypatch):
    from lcdlib.utils import timing
    from tools import fake_machine
    from lcdlib import sound
    monkeypatch.setattr(time, "sleep", lambda s: timing.sleep_ms(int(s * 1000)))
    fake_machine.PWM.log.clear()
    try:
        runpy.run_path(path(name), run_name="__main__")
        gespielt = sorted({f for f, d in _toene() if d > 0})
        assert gespielt == sorted(set(frequenzen)), gespielt
        assert _toene()[-1][1] == 0                       # am Ende ist Ruhe
    finally:
        sound.deinit()


def test_ton_7_klingel(rig, monkeypatch):
    """Taster an Pin 27 drücken -> Ton, loslassen -> Ruhe."""
    from tools import fake_machine
    from lcdlib import sound

    class Fertig(Exception):
        pass

    schritte = {"n": 0}

    def sleep(s):
        schritte["n"] += 1
        n = schritte["n"]
        if n == 5:
            fake_machine.Pin._levels[27] = 0            # drücken
        if n == 15:
            assert any(d > 0 and f == 1000 for f, d in _toene()[-1:]), _toene()[-3:]
            fake_machine.Pin._levels[27] = 1            # loslassen
        if n == 20:
            raise Fertig

    monkeypatch.setattr(time, "sleep", sleep)
    fake_machine.PWM.log.clear()
    try:
        with pytest.raises(Fertig):
            runpy.run_path(path("7_klingel.py"), run_name="__main__")
        assert _toene()[-1][1] == 0
    finally:
        fake_machine.Pin._levels[27] = 1
        sound.deinit()


def test_jedes_beispiel_wird_ausgefuehrt():
    """Jedes Beispielprogramm muss in einem Test wirklich laufen (nicht nur kompilieren)."""
    tests = os.path.dirname(os.path.abspath(__file__))
    text = ""
    for f in os.listdir(tests):
        if f.startswith("test_") and f.endswith(".py"):
            text += open(os.path.join(tests, f), encoding="utf-8").read()
    fehlt = []
    for ordner, _, dateien in os.walk(EX):
        for f in dateien:
            if f.endswith(".py") and '"{}"'.format(f) not in text:
                fehlt.append(f)
    assert not fehlt, "Beispiele ohne Test: {}".format(fehlt)


def test_drei_stufen_je_etwa_zwanzig():
    def zahl(ordner):
        n = 0
        for _, _, dateien in os.walk(os.path.join(EX, ordner)):
            n += len([f for f in dateien if f.endswith(".py")])
        return n
    assert zahl("einfach") >= 20 and zahl("mittel") >= 20 and zahl("schwer") >= 20
