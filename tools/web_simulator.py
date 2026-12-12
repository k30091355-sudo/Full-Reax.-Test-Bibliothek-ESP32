#!/usr/bin/env python3
"""
web_simulator.py – simulator.html erzeugen: der lcdlib-Simulator im Browser.

    python tools/web_simulator.py           -> schreibt simulator.html
    python tools/web_simulator.py --check   -> nur prüfen, ob sie aktuell ist

In simulator.html steckt eine Kopie der Bibliothek (lcdlib/ + fake_machine.py
+ tools/web/lauf.py). Die Seite holt sich beim Start trotzdem die NEUESTE
Bibliothek von GitHub; die Kopie wird nur benutzt, wenn das nicht klappt
(kein Internet, GitHub-Limit, Seite offline geöffnet).
"""

import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VORLAGE = os.path.join(ROOT, "tools", "web", "vorlage.html")
LAUF = os.path.join(ROOT, "tools", "web", "lauf.py")
OUT = os.path.join(ROOT, "simulator.html")
MARKE = "<!--EINGEBAUT-->"


def _lesen(pfad):
    with open(pfad, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def dateien():
    """Alle Bibliotheksdateien, die die Seite braucht: {pfad: text}."""
    out = {}
    for ordner, unter, namen in os.walk(os.path.join(ROOT, "lcdlib")):
        unter[:] = sorted(u for u in unter if u != "__pycache__")
        for n in sorted(namen):
            if n.endswith(".py"):
                p = os.path.join(ordner, n)
                out[os.path.relpath(p, ROOT).replace(os.sep, "/")] = _lesen(p)
    out["tools/fake_machine.py"] = _lesen(os.path.join(ROOT, "tools", "fake_machine.py"))
    return out


def build():
    d = dateien()
    lauf = _lesen(LAUF)
    h = hashlib.sha1()
    for k in sorted(d):
        h.update(k.encode() + b"\0" + d[k].encode() + b"\0")
    h.update(lauf.encode())
    daten = {"version": h.hexdigest()[:7], "dateien": d, "lauf": lauf}
    text = json.dumps(daten, ensure_ascii=False, sort_keys=True)
    # "<" darf im <script> nicht vorkommen (sonst könnte "</script>" es beenden)
    text = text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    vorlage = _lesen(VORLAGE)
    if vorlage.count(MARKE) != 1:
        raise SystemExit("Marke " + MARKE + " fehlt in " + VORLAGE)
    block = '<script id="eingebaut" type="application/json">' + text + "</script>"
    return vorlage.replace(MARKE, block)


def main(argv):
    neu = build()
    if "--check" in argv:
        alt = _lesen(OUT) if os.path.exists(OUT) else ""
        if alt != neu:
            print("simulator.html ist veraltet – bitte `python tools/web_simulator.py` ausführen.")
            return 1
        print("simulator.html ist aktuell.")
        return 0
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(neu)
    print("geschrieben:", os.path.relpath(OUT, ROOT), "({} kB)".format(len(neu.encode()) // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
