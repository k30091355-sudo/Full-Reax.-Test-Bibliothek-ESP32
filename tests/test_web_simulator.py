"""
Tests für den Web-Simulator (simulator.html + tools/web/lauf.py).

- Die Laufzeit lauf.py wird mit einer Test-Brücke statt des Browsers geprüft
  (eigener Prozess, siehe tests/web/lauf_szenario.py).
- Der echte Browser-Test (tests/web/e2e.js) läuft nur, wenn eine lokale
  Pyodide-Kopie angegeben ist:  LCDLIB_PYODIDE=/pfad/zu/pyodide/0.29.5
"""

import json
import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SZENARIO = os.path.join(ROOT, "tests", "web", "lauf_szenario.py")

LCD = {"art": "lcd", "id": "lcd1", "cols": 20, "rows": 4, "adresse": 0x27, "sda": 21, "scl": 22}
LED = {"art": "led", "id": "led1", "pin": 2}
PIEZO = {"art": "piezo", "id": "pz1", "pin": 4}
OK = {"art": "taster", "id": "ok", "pin": 27}


def lauf(tmp_path, code, bauteile, plan=(), ende=None):
    auftrag = {"code": code, "aufbau": {"bauteile": bauteile, "jetzt": [2026, 5, 4, 12, 30, 0]},
               "plan": list(plan), "ende": ende}
    r = subprocess.run([sys.executable, SZENARIO], input=json.dumps(auftrag), text=True,
                       capture_output=True, cwd=str(tmp_path), timeout=120)
    assert "=====ERGEBNIS=====" in r.stdout, r.stdout + r.stderr
    ausgabe, daten = r.stdout.split("=====ERGEBNIS=====", 1)
    out = json.loads(daten)
    out["ausgabe"] = ausgabe + r.stderr
    return out


def zeilen(bild, lcd="lcd1"):
    return ["".join(chr(c) for c in r) for r in bild["lcd"][lcd]["zeilen"]]


def taste(t, pin, dauer=120):
    return [[t, {"t": "pin", "pin": pin, "wert": 0}], [t + dauer, {"t": "pin", "pin": pin, "wert": 1}]]


def test_html_ist_aktuell():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "web_simulator.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_html_enthaelt_ganze_bibliothek():
    with open(os.path.join(ROOT, "simulator.html"), encoding="utf-8") as f:
        html = f.read()
    m = re.search(r'<script id="eingebaut" type="application/json">(.*?)</script>', html, re.S)
    assert m and "<" not in m.group(1)
    daten = json.loads(m.group(1))
    erwartet = set()
    for ordner, unter, namen in os.walk(os.path.join(ROOT, "lcdlib")):
        unter[:] = [u for u in unter if u != "__pycache__"]
        erwartet |= {os.path.relpath(os.path.join(ordner, n), ROOT).replace(os.sep, "/")
                     for n in namen if n.endswith(".py")}
    assert set(daten["dateien"]) == erwartet | {"tools/fake_machine.py"}
    assert "def browser_starten" in daten["lauf"]
    # Seite holt die neueste Bibliothek von GitHub (main)
    assert "api.github.com/repos/${REPO}/git/trees/main" in html
    assert "pyodide@0.29.5" in html


def test_hallo_lcd(tmp_path):
    code = ("import lcdlib\nlcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)\n"
            "lcdlib.print_center(1, 'Hallo Welt!')\nprint('fertig gedruckt')\n")
    r = lauf(tmp_path, code, [LCD])
    assert r["erg"] == "fertig"
    assert "Hallo Welt!" in zeilen(r["bilder"][-1][1])[1]
    assert "fertig gedruckt" in r["ausgabe"]
    assert r["zeichen"] >= 100          # LCD-Schrift für die Seite (ASCII + ä ö ü ß °)


def test_taster_schaltet_led(tmp_path):
    code = ("from machine import Pin\nfrom time import sleep_ms\n"
            "t = Pin(27, Pin.IN, Pin.PULL_UP)\nled = Pin(2, Pin.OUT)\n"
            "while True:\n    led.value(1 if t.value() == 0 else 0)\n    sleep_ms(5)\n")
    r = lauf(tmp_path, code, [LED, OK], plan=taste(300, 27, 200), ende=1000)
    assert r["erg"] == "gestoppt"
    leds = [(t, b["pins"].get("2")) for t, b in r["bilder"]]
    assert any(v == 1 for t, v in leds if 300 < t < 500)
    assert leds[0][1] in (None, 0) and leds[-1][1] == 0
    assert "gestoppt" in r["ausgabe"]


def test_stopp_schaltet_ton_aus(tmp_path):
    code = "from lcdlib import tone\nfrom time import sleep\ntone(4, 880)\nwhile True:\n    sleep(1)\n"
    r = lauf(tmp_path, code, [PIEZO], ende=500)
    assert r["erg"] == "gestoppt"
    assert any(b["pwm"].get("4", [0, 0])[1] > 0 for _, b in r["bilder"][:-1])
    assert r["bilder"][-1][1]["pwm"]["4"][1] == 0


def test_falsch_verkabelt_wird_erklaert(tmp_path):
    code = "import lcdlib\nlcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)\n"
    falsch = dict(LCD, sda=18)          # LCD hängt an anderen Pins als im Code
    r = lauf(tmp_path, code, [falsch])
    assert r["erg"] == "fehler"
    assert "Verkabelung" in r["ausgabe"] or "I2C" in r["ausgabe"]


def test_tippfehler_wird_erklaert(tmp_path):
    code = "import lcdlib\nlcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)\nlcdlib.print_centre(1, 'x')\n"
    r = lauf(tmp_path, code, [LCD])
    assert r["erg"] == "fehler"
    assert "print_center" in r["ausgabe"]


def test_menue_mit_tastern(tmp_path):
    code = ("import lcdlib\nlcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)\n"
            "lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)\n"
            "m = lcdlib.Menu('WAHL')\nm.add('Eins', value=1)\nm.add('Zwei', value=2)\n"
            "print('gewaehlt', m.run())\n")
    tasten = [{"art": "taster", "id": "t%d" % p, "pin": p} for p in (32, 33, 25, 26, 27)]
    r = lauf(tmp_path, code, [LCD] + tasten, plan=taste(300, 33) + taste(700, 27))
    assert r["erg"] == "fertig"
    assert "gewaehlt 2" in r["ausgabe"]


def test_dateien_bleiben_im_projektordner(tmp_path):
    code = "import json\nwith open('speicher.json', 'w') as f:\n    json.dump({'a': 1}, f)\n"
    r = lauf(tmp_path, code, [])
    assert r["erg"] == "fertig"
    assert "speicher.json" in r["dateien"]


def test_oled_wird_gezeichnet(tmp_path):
    code = "from lcdlib import oled\noled.init(sda=21, scl=22)\noled.print('Hallo!')\n"
    r = lauf(tmp_path, code, [{"art": "oled", "id": "o1", "adresse": 0x3C, "chip": "SSD1306", "sda": 21, "scl": 22}])
    assert r["erg"] == "fertig", r["ausgabe"]
    bild = r["bilder"][-1][1]["oled"]["o1"]
    assert bild["an"] and bild["ram"].strip("0")


def _e2e_moeglich():
    pyo = os.environ.get("LCDLIB_PYODIDE")
    if not pyo or not os.path.exists(os.path.join(pyo, "pyodide.asm.wasm")):
        return None
    if not shutil.which("node"):
        return None
    return pyo


@pytest.mark.parametrize("modus", ["live", "offline"])
def test_browser(modus):
    pyo = _e2e_moeglich()
    if not pyo:
        pytest.skip("Browser-Test: LCDLIB_PYODIDE (lokale Pyodide-Kopie) und node nötig")
    env = dict(os.environ)
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env["NODE_PATH"] = os.pathsep.join(p for p in (env.get("NODE_PATH"), npm) if p)
    r = subprocess.run(["node", os.path.join(ROOT, "tests", "web", "e2e.js"), pyo, modus],
                       capture_output=True, text=True, env=env, timeout=600)
    assert r.returncode == 0 and r.stdout.strip().endswith("OK"), r.stdout + r.stderr
