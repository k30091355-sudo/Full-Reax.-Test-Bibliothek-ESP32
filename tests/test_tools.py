# Werkzeuge laufen fehlerfrei (eigener Prozess, da sie die Uhr ersetzen)
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*args):
    return subprocess.run([sys.executable] + list(args), cwd=ROOT, capture_output=True,
                          text=True, timeout=120)


def test_skizzen_tool_runs_all_scenes():
    r = run("tools/skizzen.py", "--print")
    assert r.returncode == 0, r.stderr
    assert r.stdout.count("┌") >= 30
    assert "hell hinterlegt" in r.stdout


def test_benchmark_tool_runs():
    r = run("tools/benchmark.py")
    assert r.returncode == 0, r.stderr
    assert "schneller" in r.stdout


def test_anleitung_bilder_vollstaendig():
    import re
    r = run("tools/anleitung_bilder.py")
    assert r.returncode == 0, r.stderr
    text = ""
    for name in ("ANLEITUNG.md", "ANLEITUNG_CMD.md", "OLED.md"):
        text += open(os.path.join(ROOT, "docs", name), encoding="utf-8").read()
    used = set(re.findall(r"bilder/([a-z0-9_]+\.svg)", text))
    have = set(f for f in os.listdir(os.path.join(ROOT, "docs", "bilder")) if f.endswith(".svg"))
    assert used and used <= have, used - have       # kein Bild fehlt
    assert have <= used, have - used                # kein Bild ungenutzt


def test_anleitungen_links():
    """Sprungmarken (#...) und Verweise zwischen den Anleitungen zeigen auf
    vorhandene Überschriften (wie GitHub sie bildet)."""
    import re

    def slugs(text):
        code = re.sub(r"```.*?```", "", text, flags=re.S)
        out = set()
        for h in re.findall(r"^#{1,6} (.+)$", code, re.M):
            t = re.sub(r"[^\w\- ]", "", h.strip().lower())
            out.add(t.replace(" ", "-"))
        return out

    docs = os.path.join(ROOT, "docs")
    files = {n: open(os.path.join(docs, n), encoding="utf-8").read()
             for n in os.listdir(docs) if n.endswith(".md")}
    bad = []
    for name, text in files.items():
        for target, anchor in re.findall(r"\]\(([A-Z_]*\.md)?#([^)]+)\)", text):
            other = files.get(target or name)
            if other is None:
                assert os.path.exists(os.path.join(docs, target)), target
                continue
            if anchor not in slugs(other):
                bad.append((name, target, anchor))
    assert not bad, bad


def test_anleitung_menue_aktuell():
    """docs/MENUE_TASTATUR.md: jeder Code-Schritt läuft im Emulator und die
    Datei passt zum Generator."""
    r = run("tools/anleitung_menue.py", "--check")
    assert r.returncode == 0, r.stdout + r.stderr


def test_fehler_doku_aktuell():
    """docs/FEHLER.md passt zu lcdlib/hilfe.py und allen Bibliotheksmeldungen."""
    r = run("tools/fehler_doku.py", "--check")
    assert r.returncode == 0, r.stdout + r.stderr


def test_package_json_enthaelt_alle_dateien():
    """mip-Installation: package.json listet jede .py-Datei aus lcdlib/."""
    import json
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pkg = json.load(open(os.path.join(root, "package.json"), encoding="utf-8"))
    listed = {dst for dst, src in pkg["urls"]}
    files = set()
    for base, dirs, names in os.walk(os.path.join(root, "lcdlib")):
        if "__pycache__" in base:
            continue
        for n in names:
            if n.endswith(".py"):
                files.add(os.path.relpath(os.path.join(base, n), root).replace(os.sep, "/"))
    assert files == listed, (files - listed, listed - files)


def test_alles_kompiliert_mit_micropython():
    """Jede Bibliotheksdatei lässt sich mit mpy-cross (MicroPython) übersetzen."""
    import shutil
    import tempfile
    exe = shutil.which("mpy-cross")
    if exe is None:
        import pytest
        pytest.skip("mpy-cross nicht installiert")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(tempfile.mkdtemp(), "x.mpy")
    for base, dirs, names in os.walk(os.path.join(root, "lcdlib")):
        for n in names:
            if n.endswith(".py"):
                r = subprocess.run([exe, "-o", out, os.path.join(base, n)],
                                   capture_output=True, text=True)
                assert r.returncode == 0, (n, r.stderr)
