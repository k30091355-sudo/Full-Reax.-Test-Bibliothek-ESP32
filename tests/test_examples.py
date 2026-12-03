# Alle Beispielprogramme mit simulierten Tastendrücken ausführen
import os
import runpy
import time

import pytest

from lcdlib import state
from lcdlib.input.cursor import CHAR, NEXT

EX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples")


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
    if "uhr" in name:
        from tools import fake_machine
        fake_machine.attach_rtc("DS3231", (2026, 12, 3, 14, 30, 0))
    try:
        runpy.run_path(os.path.join(EX, name), run_name="__main__")
    finally:
        from lcdlib import rtc, sound
        sound.deinit()
        rtc.deinit()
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
        runpy.run_path(os.path.join(EX, "12_sd_karte.py"), run_name="__main__")
    finally:
        monkeypatch.setattr(sd, "init", real_init)
    assert sd.exists("AA.csv") or sd.exists("A.csv")
    sd.deinit()


def test_examples_compile():
    for f in os.listdir(EX):
        if f.endswith(".py"):
            compile(open(os.path.join(EX, f), encoding="utf-8").read(), f, "exec")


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
        runpy.run_path(os.path.join(EX, "17_uhr.py"), run_name="__main__")
    finally:
        rtc.deinit()
    assert outer == [] and rig.script == []
    assert seen[0][0].startswith("FREITAG")
    assert seen[0][1].strip() == "02.01.2026"
    assert seen[0][3].endswith("21.5°C     OK=MENÜ")
    assert chip.current().date().isoformat() == "2026-01-02"
