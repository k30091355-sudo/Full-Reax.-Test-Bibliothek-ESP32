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
