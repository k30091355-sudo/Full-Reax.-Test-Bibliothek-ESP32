# Läuft lcdlib auf MicroPython (ESP32) genauso wie am PC?
#
# Jeder Beispiel-Test aus test_beispiele.py wird hier noch einmal ausgeführt und
# dabei aufgenommen (tests/aufnahme.py). Die Aufnahme spielt tools/mp_wiedergabe.py
#   1. mit CPython ab  – Gegenprobe: die Wiedergabe selbst muss exakt stimmen
#   2. mit MicroPython – muss dasselbe LCD-Bild, dieselben Töne, OLED-Bilder und
#      dieselbe Konsolenausgabe ergeben.
# MicroPython: Programm "micropython" im PATH oder Umgebungsvariable LCDLIB_MICROPYTHON
# (z. B. der Unix-Port von micropython.org). Fehlt es, wird Teil 2 übersprungen.
import inspect
import json
import os
import shutil
import subprocess
import sys

import pytest

import aufnahme
import test_beispiele
from test_beispiele import listen_ordner  # noqa: F401  (Fixture)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIEDERGABE = os.path.join(ROOT, "tools", "mp_wiedergabe.py")
OHNE = ("test_11_wlan_transfer",)       # braucht den Empfänger am PC (echtes Netz)

TESTS = sorted(n for n in dir(test_beispiele)
               if n.startswith("test_") and n not in OHNE)


def micropython():
    mp = os.environ.get("LCDLIB_MICROPYTHON") or shutil.which("micropython")
    return mp if mp and os.path.exists(mp) else None


def aufnehmen(name, request):
    f = getattr(test_beispiele, name)
    request.getfixturevalue("listen_ordner")   # autouse nur in test_beispiele.py
    aufnahme.start()
    try:
        f(**{p: request.getfixturevalue(p) for p in inspect.signature(f).parameters})
    finally:
        recs = aufnahme.stop()
    assert len(recs) == 1, "genau ein Beispiel pro Test erwartet"
    return recs[0]


def abspielen(programm, rec, tmp_path, wer):
    arbeit = tmp_path / ("lauf_" + wer)
    arbeit.mkdir()
    a = arbeit / "aufnahme.json"
    e = arbeit / "ergebnis.json"
    a.write_text(json.dumps(rec), encoding="utf-8")
    r = subprocess.run([programm, WIEDERGABE, str(a), str(e), str(arbeit), ROOT],
                       capture_output=True, text=True, timeout=300, cwd=str(arbeit))
    assert r.returncode == 0 and e.exists(), "{} bricht ab:\n{}\n{}".format(
        wer, r.stdout[-3000:], r.stderr[-3000:])
    erg = json.loads(e.read_text(encoding="utf-8"))
    erg["konsole"] = r.stdout
    return erg


def lesbar(schirm):
    out = []
    for zeile in schirm:
        b = bytes.fromhex(zeile)
        out.append("|" + "".join(chr(c) if 32 <= c < 127 else "·" for c in b) + "|")
    return "\n".join(out)


def vergleichen(rec, erg, wer):
    assert erg["fehler"] is None, "{}: Absturz\n{}".format(wer, erg["fehler"])
    for i, (soll, ist) in enumerate(zip(rec["ereignisse"], erg["schirme"])):
        assert soll[-1] == ist, "{}: LCD weicht ab vor Eingriff {} ({}):\nPC:\n{}\n{}:\n{}".format(
            wer, i, soll[1:-1], lesbar(soll[-1]), wer, lesbar(ist))
    assert erg["ereignisse_rest"] == 0, "{}: {} Eingriffe nicht erreicht".format(
        wer, erg["ereignisse_rest"])
    assert erg["zufall_rest"] == 0, "{}: Zufallszahlen anders benutzt".format(wer)
    assert erg["schirm"] == rec["schirm"], "{}: LCD am Ende anders:\nPC:\n{}\n{}:\n{}".format(
        wer, lesbar(rec["schirm"]), wer, lesbar(erg["schirm"]))
    assert (erg["beendet"], erg["schritte"]) == (rec["beendet"], rec["schritte"]), wer
    assert erg["toene"] == rec["toene"], "{}: andere Töne".format(wer)
    assert erg["oleds"] == rec["oleds"], "{}: anderes OLED-Bild".format(wer)
    assert erg["konsole"] == rec["konsole"], "{}: andere Konsolenausgabe:\nPC:\n{}\n{}:\n{}".format(
        wer, rec["konsole"][-1500:], wer, erg["konsole"][-1500:])


@pytest.mark.parametrize("name", TESTS)
def test_gleich_auf_pc_und_micropython(name, request, tmp_path):
    rec = aufnehmen(name, request)
    vergleichen(rec, abspielen(sys.executable, rec, tmp_path, "CPython"), "CPython")
    mp = micropython()
    if mp is None:
        pytest.skip("MicroPython (Unix-Port) nicht installiert")
    vergleichen(rec, abspielen(mp, rec, tmp_path, "MicroPython"), "MicroPython")
