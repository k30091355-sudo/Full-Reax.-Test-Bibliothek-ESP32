#!/usr/bin/env python3
"""
api_doku.py – docs/API.md erzeugen: ALLE Befehle der Bibliothek mit genauen
Parametern, direkt aus dem Quellcode gelesen (support/pruefer.py).

    python tools/api_doku.py           -> schreibt docs/API.md
    python tools/api_doku.py --check   -> nur prüfen, ob sie aktuell ist
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "support"))

import pruefer  # noqa: E402

OUT = os.path.join(ROOT, "docs", "API.md")

# Methoden, die nur für eigene Ansichten (Screen-Unterklassen) gedacht sind
INTERN = {"draw", "handle", "tick", "on_open", "on_close", "build", "activate",
          "draw_input_line", "shown_value", "can_add", "removed_keys",
          "default_layout", "changed", "visible_count"}
# Variablenname, unter dem man Objekte einer Klasse meist anspricht
VAR = {"Menu": "menu", "Keyboard": "kb", "NumberKeyboard": "kb", "Form": "form",
       "Page": "page", "Liste": "liste", "Progress": "balken", "Loading": "laden",
       "Timer": "timer", "ScrollText": "laufschrift", "CSVFile": "datei",
       "TextViewer": "viewer", "AutoSender": "sender", "Screen": "ansicht"}


def _line(name, sig, doc):
    head = "`{}({})`".format(name, sig.text()) if sig is not None else "`{}`".format(name)
    return head + (" – " + doc if doc else "")


def build():
    lib = pruefer.library()
    root = lib.lcdlib
    L = ["# Alle Befehle (automatisch aus dem Quellcode)", "",
         "> Diese Datei wird erzeugt: `python tools/api_doku.py` – nicht von Hand ändern.",
         "> Erklärungen mit Beispielen stehen in [BEFEHLE.md](BEFEHLE.md).", "",
         "Hier steht **jeder** Befehl mit **genau** den Parametern, die es gibt.",
         "`name=Wert` heißt: darf man weglassen, dann gilt dieser Wert.", ""]
    funcs = [e for e in root.members.values() if e.kind in ("func", "inst")]
    classes = [e for e in root.members.values() if e.kind == "class"]
    consts = [e for e in root.members.values() if e.kind == "const"]
    # ------------------------------------------------ lcdlib.… nach Abschnitten
    sections = []
    for e in funcs + classes:
        if e.section not in sections:
            sections.append(e.section)
    for sec in sections:
        L += ["## lcdlib – {}".format(sec or "Allgemein"), ""]
        for name, e in root.members.items():
            if e.section != sec or e.kind not in ("func", "inst", "class"):
                continue
            if e.kind == "class" and name not in ("Menu", "Keyboard", "NumberKeyboard",
                                                  "Form", "Page"):
                pass
            short = "lcdlib." + name
            L += ["### {}({})".format(short, e.sig.text() if e.sig else ""), ""]
            if e.doc:
                L += [e.doc, ""]
            methods = [m for k, m in sorted(e.members.items())
                       if m.kind in ("func", "prop") and k not in INTERN]
            if methods and e.kind in ("class", "inst"):
                var = VAR.get(name, name.lower())
                if e.kind == "class":
                    L += ["Benutzung: `{} = lcdlib.{}(…)`, dann:".format(var, name), ""]
                for m in methods:
                    mname = m.name.split(".")[-1]
                    prefix = var if e.kind == "class" else "lcdlib." + name
                    if m.kind == "prop":
                        L.append("- `{}.{}` – {}".format(prefix, mname, m.doc or "Eigenschaft"))
                    else:
                        L.append("- " + _line("{}.{}".format(prefix, mname), m.sig, m.doc))
                L.append("")
    if consts:
        L += ["## lcdlib – Konstanten", ""]
        for e in consts:
            L.append("- `lcdlib.{}`{}".format(e.name.split(".")[-1],
                                              " = " + e.doc if e.doc else ""))
        L.append("")
    # ------------------------------------------------ Module
    for mod in pruefer.MODULES:
        m = root.members.get(mod)
        if m is None:
            continue
        L += ["## {} – `from lcdlib import {}`".format(mod, mod), ""]
        for name, e in m.members.items():
            if e.kind not in ("func", "class", "inst"):
                continue
            L += ["### {}.{}({})".format(mod, name, e.sig.text() if e.sig else ""), ""]
            if e.doc:
                L += [e.doc, ""]
            methods = [x for k, x in sorted(e.members.items())
                       if x.kind == "func" and k not in INTERN]
            if methods and e.kind == "class":
                var = VAR.get(name, name.lower())
                L += ["Benutzung: `{} = {}.{}(…)`, dann:".format(var, mod, name), ""]
                for x in methods:
                    L.append("- " + _line("{}.{}".format(var, x.name.split(".")[-1]), x.sig, x.doc))
                L.append("")
    n = sum(1 for e in lib.all_entries() if e.kind in ("func", "class", "inst"))
    L += ["---", "", "{} Befehle insgesamt.".format(n)]
    return "\n".join(L).rstrip() + "\n"


def main():
    text = build()
    if "--check" in sys.argv:
        old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if old != text:
            print("docs/API.md ist veraltet: python tools/api_doku.py")
            sys.exit(1)
        print("docs/API.md ist aktuell.")
        return
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print("geschrieben:", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
