#!/usr/bin/env python3
"""
build_mpy.py – lcdlib in .mpy-Dateien kompilieren (spart RAM auf dem ESP32)
und package.json für "mpremote mip install" aktualisieren.

    pip install mpy-cross
    python tools/build_mpy.py            # -> build/lcdlib/**/*.mpy
    python tools/build_mpy.py --package  # nur package.json neu schreiben
"""

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "lcdlib")
OUT = os.path.join(ROOT, "build")
REPO = "github:k30091355-sudo/Full-Reax.-Test-Bibliothek-ESP32"


def sources():
    for base, dirs, files in os.walk(SRC):
        dirs.sort()
        for f in sorted(files):
            if f.endswith(".py"):
                yield os.path.relpath(os.path.join(base, f), ROOT).replace(os.sep, "/")


def write_package():
    version = "1.0.0"
    with open(os.path.join(SRC, "__init__.py"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("__version__"):
                version = line.split('"')[1]
    pkg = {"version": version, "urls": [[p, REPO + "/" + p] for p in sources()]}
    with open(os.path.join(ROOT, "package.json"), "w", encoding="utf-8") as f:
        json.dump(pkg, f, indent=2)
        f.write("\n")
    print("package.json geschrieben ({} Dateien)".format(len(pkg["urls"])))


def build():
    count = 0
    for rel in sources():
        out = os.path.join(OUT, rel[:-3] + ".mpy")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        r = subprocess.run(["mpy-cross", "-o", out, os.path.join(ROOT, rel)],
                           capture_output=True, text=True)
        if r.returncode:
            print("FEHLER", rel, r.stderr)
            sys.exit(1)
        count += 1
    print("{} Dateien kompiliert nach {}".format(count, os.path.join(OUT, "lcdlib")))
    print("Kopieren:  mpremote cp -r build/lcdlib :")


if __name__ == "__main__":
    write_package()
    if "--package" not in sys.argv:
        build()
