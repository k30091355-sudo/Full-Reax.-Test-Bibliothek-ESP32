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
    try:
        runpy.run_path(os.path.join(EX, name), run_name="__main__")
    finally:
        from lcdlib import sound
        sound.deinit()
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
