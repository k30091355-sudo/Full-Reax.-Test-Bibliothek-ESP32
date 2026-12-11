#!/usr/bin/env python3
"""
fehler_doku.py – docs/FEHLER.md erzeugen: jede Fehlermeldung mit Lösung.

Quellen (damit die Liste nie veraltet):
  * lcdlib/hilfe.py   – Python-Fehler (NameError, TypeError …) mit Erklärung
  * lcdlib/**/*.py    – alle Meldungen der Bibliothek (report/LCDError)

    python tools/fehler_doku.py           -> schreibt docs/FEHLER.md und
                                             docs/fehlerliste.html (mit Suchfeld)
    python tools/fehler_doku.py --check   -> nur prüfen, ob beide aktuell sind
"""

import ast
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from lcdlib import hilfe  # noqa: E402

OUT = os.path.join(ROOT, "docs", "FEHLER.md")
OUT_HTML = os.path.join(ROOT, "docs", "fehlerliste.html")
VORLAGE = os.path.join(ROOT, "tools", "fehlerliste_vorlage.html")
MP_MELDUNGEN = os.path.join(ROOT, "tests", "daten", "micropython_fehler.tsv")

# Andere Schreibweisen derselben Fehler (PC-Python, ältere Versionen) –
# damit Suche und KI-Support sie auch finden.
ALIASES = {
    "lokal": ["UnboundLocalError: cannot access local variable 'x' where it is not "
              "associated with a value",
              "UnboundLocalError: local variable 'x' referenced before assignment"],
    "name": ["NameError: name 'Zeit' is not defined"],
    "zu_wenig": ["TypeError: function missing 1 required positional arguments",
                 "TypeError: f() missing 1 required positional argument: 'zeit'",
                 "TypeError: f() takes 0 positional arguments but 1 was given"],
    "keyword": ["TypeError: f() got an unexpected keyword argument 'secnds'"],
    "none_rechnen": ["TypeError: unsupported types for __lt__: 'NoneType', 'int'",
                     "TypeError: can't convert NoneType to int",
                     "TypeError: '>' not supported between instances of 'NoneType' and 'int'",
                     "TypeError: unsupported operand type(s) for +: 'int' and 'NoneType'"],
    "text_zahl": ["TypeError: unsupported types for __add__: 'str', 'int'",
                  "TypeError: can only concatenate str (not \"int\") to str"],
    "vergleich": ["TypeError: '<' not supported between instances of 'str' and 'int'"],
    "aufruf": ["TypeError: 'NoneType' object isn't callable",
               "TypeError: 'int' object is not callable"],
    "index_typ": ["TypeError: 'NoneType' object is not subscriptable"],
    "iterierbar": ["TypeError: 'int' object is not iterable"],
    "zuweisung": ["TypeError: 'str' object does not support item assignment"],
    "attr_modul": ["AttributeError: module 'lcdlib' has no attribute 'crdits'"],
    "import_lcdlib": ["ImportError: no module named 'lcdlib.sound'",
                      "ModuleNotFoundError: No module named 'lcdlib'"],
    "import_machine": ["ModuleNotFoundError: No module named 'machine'"],
    "import_name": ["ImportError: cannot import name 'credits' from 'lcdlib'"],
    "int_text": ["ValueError: invalid literal for int() with base 10: 'abc'"],
    "null": ["ZeroDivisionError: integer division or modulo by zero",
             "ZeroDivisionError: division by zero"],
    "datei": ["OSError: [Errno 2] No such file or directory"],
    "wlan_ram": ["OSError: [Errno 12] ENOMEM"],
    "netz": ["OSError: [Errno 104] ECONNRESET", "OSError: [Errno 111] ECONNREFUSED"],
    "timeout": ["OSError: [Errno 110] ETIMEDOUT"],
    "rekursion": ["RecursionError: maximum recursion depth exceeded",
                  "***ERROR*** A stack overflow in task mp_task has been detected."],
    "einrueckung": ["IndentationError: unindent doesn't match any outer indent level",
                    "IndentationError: expected an indented block"],
    "break": ["SyntaxError: 'continue' not properly in loop"],
    "syntax": ["SyntaxError: can't assign to expression"],
}

GROUPS = [   # (Dateipfad-Anfang, Überschrift)
    ("lcdlib/core", "LCD und I²C"),
    ("lcdlib/__init__", "LCD und I²C"),
    ("lcdlib/state", "LCD und I²C"),
    ("lcdlib/compat", "LCD und I²C"),
    ("lcdlib/input", "Tasten"),
    ("lcdlib/menus", "Menüs, Tastaturen, Seiten"),
    ("lcdlib/ui", "Meldungen und UI-Elemente"),
    ("lcdlib/lists", "Listen"),
    ("lcdlib/sound", "Ton (TON-FEHLER)"),
    ("lcdlib/oled", "OLED (OLED-FEHLER)"),
    ("lcdlib/rtc", "Uhrzeitmodul"),
    ("lcdlib/sd", "SD-Karte"),
    ("lcdlib/transfer", "WLAN-Übertragung"),
]


def _text(node):
    """Meldungstext aus einem AST-Ausdruck; Platzhalter {} werden zu „…“."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else "…" for v in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _text(node.left), _text(node.right)
        return (a or "…") + (b or "…") if (a or b) else None
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
            and node.func.attr == "format":
        t = _text(node.func.value)
        if t is None:
            return None
        out, i = "", 0
        while i < len(t):
            if t[i] == "{" and i + 1 < len(t) and t[i + 1] != "{":
                j = t.find("}", i)
                out += "…"
                i = j + 1
            else:
                out += t[i]
                i += 1
        return out
    return None


def library_messages():
    """Alle Meldungen aus lcdlib: Liste von (Gruppe, Text), ohne Doppelte."""
    seen, out = set(), []
    for base, dirs, files in os.walk(os.path.join(ROOT, "lcdlib")):
        dirs.sort()
        for f in sorted(files):
            if not f.endswith(".py") or f == "hilfe.py":
                continue
            path = os.path.join(base, f)
            rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
            tree = ast.parse(open(path, encoding="utf-8").read())
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call) or not node.args:
                    continue
                fn = node.func
                name = fn.id if isinstance(fn, ast.Name) else getattr(fn, "attr", "")
                if name not in ("report", "_report", "_lcd_report", "LCDError"):
                    continue
                text = _text(node.args[0])
                if not text or text in seen:
                    continue
                seen.add(text)
                group = next((g for p, g in GROUPS if rel.startswith(p)), "Sonstiges")
                out.append((group, text))
    order = [g for _, g in GROUPS]
    out.sort(key=lambda x: (order.index(x[0]) if x[0] in order else 99, x[1].lower()))
    return out


def build():
    L = ["# Fehlermeldungen und Lösungen", "",
         "> Diese Datei wird erzeugt: `python tools/fehler_doku.py` – nicht von Hand ändern.",
         "",
         "**Tipp:** Ganz unten im Programm `lcdlib.run(An, globals())` statt `An()`",
         "schreiben. Dann steht bei einem Absturz in der Kommandozeile automatisch,",
         "in welcher Zeile der Fehler ist und was du ändern musst. Fehler in Menü-",
         "und Tastenfunktionen erklärt lcdlib sogar ohne `run` automatisch.",
         "",
         "**Fehler ohne Erklärung?** Die rote Meldung kopieren und in der",
         "Kommandozeile `lcdlib.erklaere(\"NameError: name 'zeit' isn't defined\")`",
         "eintippen – oder `lcdlib.warum()` für den letzten Fehler.",
         "",
         "**Suchen:** Strg+F – oder die Fehlerliste mit Suchfeld öffnen:",
         "[fehlerliste.html](fehlerliste.html) (im Browser).",
         "",
         "So liest du eine Fehlermeldung in Thonny:",
         "",
         "```",
         "Traceback (most recent call last):",
         "  File \"<stdin>\", line 258, in Trainieren    ← von hier aufgerufen",
         "  File \"<stdin>\", line 107, in Reax_Test     ← HIER ist der Fehler (letzte Zeile)",
         "TypeError: function takes 1 positional arguments but 0 were given   ← was los ist",
         "```",
         "",
         "Die **letzte** `File …, line …`-Zeile ist die Stelle, die **unterste** Zeile",
         "sagt, welcher Fehler es ist. Unten diesen Fehler suchen (Strg+F).",
         "",
         "## Fehler von Python (Absturz mit Traceback)", ""]
    for rule in hilfe.RULES:
        kind, _, msg = rule[3].partition(": ")
        L.append("### " + rule[3])
        L.append("")
        for alias in ALIASES.get(rule[0], []):
            L.append("Auch so: `{}`  ".format(alias))
        if ALIASES.get(rule[0]):
            L.append("")
        lines = hilfe.explain_text(kind, msg)
        for line in lines:
            if line.startswith("Bedeutet: "):
                L.append("**Bedeutet:** " + line[10:])
            elif line == "So behebst du es:":
                L.append("")
                L.append("**So behebst du es:**")
                L.append("")
            elif line.startswith("          "):
                L.append(line.strip())
            elif line.startswith("  → "):
                L.append("- " + line[4:])
            else:
                L.append("- " + line.strip().split(". ", 1)[-1])
        L.append("")
    L += ["## Meldungen der Bibliothek (LCD ERROR / TON-FEHLER / OLED-FEHLER)", "",
          "Diese Meldungen schreibt lcdlib selbst in die Kommandozeile – das",
          "Programm läuft dabei meist weiter. Die Lösung steht schon im Text",
          "(„…“ steht für Werte wie Pins, Namen oder Zahlen).", ""]
    group = None
    for g, text in library_messages():
        if g != group:
            L += ["### " + g, ""]
            group = g
        lines = [t.strip() for t in text.split("\n") if t.strip()]
        L.append("- **{}**".format(lines[0]))
        for t in lines[1:]:
            L.append("  {}".format(t))
        L.append("")
    return "\n".join(L).rstrip() + "\n"


def _teile(lines):
    """explain_text-Zeilen -> (Bedeutet, [Lösungen])."""
    bedeutet, loes = "", []
    for line in lines:
        if line.startswith("Bedeutet: "):
            bedeutet = line[10:]
        elif line == "So behebst du es:":
            continue
        elif line.startswith("          "):
            bedeutet += " " + line.strip()
        elif line.startswith("  → "):
            loes.append(line[4:])
        else:
            loes.append(line.strip().split(". ", 1)[-1])
    return bedeutet, loes


def echte_meldungen():
    """Echte MicroPython-Meldungen (tests/daten) je Regel – für die Suche."""
    out = {}
    if not os.path.exists(MP_MELDUNGEN):
        return out
    with open(MP_MELDUNGEN, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            _, kind, msg = (line.rstrip("\n").split("\t") + [""])[:3]
            rule = hilfe.find_rule(kind, msg)
            if rule is None:
                continue
            text = "{}: {}".format(kind, msg) if msg else kind
            lst = out.setdefault(rule[0], [])
            if text not in lst and text != rule[3]:
                lst.append(text)
    return out


def build_html():
    echt = echte_meldungen()
    regeln = []
    for rule in hilfe.RULES:
        kind, _, msg = rule[3].partition(": ")
        bedeutet, loes = _teile(hilfe.explain_text(kind, msg))
        auch = list(ALIASES.get(rule[0], []))
        auch += [a for a in echt.get(rule[0], []) if a not in auch][:8]
        regeln.append({"id": rule[0], "arten": list(rule[1]),
                       "teile": [list(alt) for alt in rule[2]],
                       "beispiel": rule[3], "auch": auch,
                       "bedeutet": bedeutet, "loesungen": loes})
    meldungen = [{"gruppe": g, "zeilen": [t.strip() for t in text.split("\n") if t.strip()]}
                 for g, text in library_messages()]
    daten = {"regeln": regeln, "meldungen": meldungen, "alias": dict(hilfe._ALIAS)}
    js = json.dumps(daten, ensure_ascii=False, indent=0).replace("</", "<\\/")
    vorlage = open(VORLAGE, encoding="utf-8").read()
    return vorlage.replace("__DATEN__", js)


def main():
    dateien = [(OUT, build()), (OUT_HTML, build_html())]
    if "--check" in sys.argv:
        alt = False
        for pfad, text in dateien:
            old = open(pfad, encoding="utf-8").read() if os.path.exists(pfad) else ""
            if old != text:
                print("{} ist veraltet: python tools/fehler_doku.py".format(
                    os.path.relpath(pfad, ROOT).replace(os.sep, "/")))
                alt = True
        if alt:
            sys.exit(1)
        print("docs/FEHLER.md und docs/fehlerliste.html sind aktuell.")
        return
    for pfad, text in dateien:
        with open(pfad, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("geschrieben:", os.path.relpath(pfad, ROOT).replace(os.sep, "/"))


if __name__ == "__main__":
    main()
