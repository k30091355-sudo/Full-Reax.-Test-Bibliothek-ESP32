#!/usr/bin/env python3
# support/server.py
# KI-Support für lcdlib: eine Chat-Webseite, die Fragen zur Bibliothek mit
# einem lokalen KI-Modell (Ollama) beantwortet.
#
# Ablauf: Die Doku (docs/*.md, README.md, support/wissen.md) wird in kleine
# Abschnitte zerlegt. Zu jeder Frage werden die passendsten Abschnitte gesucht
# und zusammen mit der Frage an Ollama geschickt. So kennt die KI die
# Bibliothek, ohne dass die ganze Doku (zu groß) mitgeschickt werden muss.
#
# Start:   python support/server.py
#          python support/server.py --model gemma3:4b --port 8080
#          python support/server.py --lan      (auch für andere Geräte im WLAN)
#          python support/server.py --tokens 30000   (mehr Tokens pro PC)
# Dann im Browser: http://localhost:8080
#
# Extras: Bilder (Foto vom Aufbau, Screenshot) mitschicken, drei Stufen
# (Schnell / Normal / Gründlich) und ein Token-Guthaben pro PC, das alle
# 120 Minuten wieder voll wird. Der eigene PC (localhost) hat unbegrenzt.
#
# Braucht nur Python 3.8+ und Ollama (https://ollama.com). Keine Zusatzpakete.

import argparse
import base64
import binascii
import json
import math
import os
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

try:
    import pruefer          # Code-Prüfer + alle Befehle der Bibliothek
except Exception as _e:     # pragma: no cover – Support läuft trotzdem
    print("Hinweis: Code-Prüfer nicht verfügbar:", _e)
    pruefer = None

DEFAULTS = {
    "model": "gemma3:4b",
    "ollama": "http://localhost:11434",
    "port": 8080,
    "context_chars": 7000,      # so viel Doku wird pro Frage mitgeschickt
    "history": 6,               # so viele frühere Nachrichten werden mitgeschickt
    "num_ctx": 8192,            # Kontextgröße für Ollama (Tokens)
    "temperature": 0.2,
    # Token-Guthaben (gilt für Besucher, z. B. über den Cloudflare-Link oder WLAN)
    "tokens": 20000,            # pro PC: reicht für ca. 10 Bilder + 30 Minuten Fragen
    "periode_min": 120,         # danach ist das Guthaben wieder voll
    "bild_kosten": 600,         # Tokens pro Bild
    "ip_faktor": 5,             # ein Internetanschluss zusammen höchstens 5 × tokens
    "lokal_begrenzt": False,    # True: auch der eigene PC hat nur das Guthaben
    "max_bilder": 4,            # Bilder pro Frage
    "selbstkorrektur": True,    # erfundene Befehle in der Antwort: KI schreibt sie neu
    "bild_abschreiben": True,   # Text auf Bildern erst abschreiben und sicher prüfen
}

# So viel Code bekommt die KI höchstens (längere Programme werden klug gekürzt;
# der Code-Prüfer sieht immer alles).
MAX_CODE = {"schnell": 5000, "normal": 8000, "gruendlich": 16000}

# Aufwand: wie schnell bzw. wie gründlich geantwortet wird.
#   faktor      – so viel mal mehr Tokens kostet eine Antwort
#   doku        – so viel Doku wird mitgeschickt (× context_chars)
#   num_predict – höchstens so viele Tokens lang ist die Antwort
STUFEN = {
    "schnell": {
        "name": "Schnell", "faktor": 1.0, "doku": 0.5, "num_ctx": 4096, "num_predict": 400,
        "hinweis": "AUFWAND SCHNELL: Antworte sehr kurz – höchstens 4 Sätze, "
                   "Code nur die eine nötige Zeile bzw. Funktion.",
    },
    "normal": {
        "name": "Normal", "faktor": 1.5, "doku": 1.0, "num_ctx": 8192, "num_predict": 1000,
        "hinweis": "",
    },
    "gruendlich": {
        "name": "Gründlich", "faktor": 2.5, "doku": 1.6, "num_ctx": 12288, "num_predict": 2000,
        "hinweis": "AUFWAND GRÜNDLICH: Lies den Code der Person Zeile für Zeile. Prüfe "
                   "jede Stelle, die mit der Frage zu tun hat, und kontrolliere deine "
                   "Lösung, bevor du antwortest. Erkläre Schritt für Schritt, warum.\n"
                   "Denke ZUERST nach und schreib das kurz zwischen <denken> und "
                   "</denken> (höchstens 6 kurze Stichpunkte): Was genau wird gefragt? "
                   "Welche Zeile bzw. welcher Befehl ist betroffen? Was sagen die "
                   "DOKU-AUSZÜGE und die automatische Prüfung dazu? Stimmt meine Lösung "
                   "wirklich (Befehl vorhanden, Werte richtig, Einrückung)? Danach "
                   "</denken> und dann die eigentliche Antwort.",
    },
}

# Diese Dateien bilden das Wissen der KI (relativ zum Projektordner).
SOURCES = [
    "support/wissen.md",
    "docs/FEHLER.md",
    "docs/BEFEHLE.md",
    "docs/API.md",
    "docs/ANLEITUNG.md",
    "docs/HARDWARE.md",
    "docs/OLED.md",
    "docs/SCHALTPLAN.md",
    "docs/ANLEITUNG_CMD.md",
    "README.md",
]
# Bevorzugte Quellen bekommen bei der Suche einen kleinen Bonus.
BOOST = {"support/wissen.md": 1.3, "docs/FEHLER.md": 1.25, "docs/BEFEHLE.md": 1.2}

SYSTEM_PROMPT = """Du bist der Support für die MicroPython-Bibliothek „lcdlib“ \
(ESP32 mit I²C-LCD, z. B. 20x4, Programmierung mit Thonny). Die Fragenden \
sind meist Anfänger.

SO ANTWORTEST DU:
1. Beantworte GENAU die gestellte Frage – nicht mehr. Kein allgemeines \
Lehrbuch, keine Einleitung wie „Gute Frage“, keine Zusammenfassung am Ende.
2. Der erste Satz ist schon die Antwort bzw. die Ursache des Fehlers.
3. Bei Fehlern im Code: Nenne die genaue Stelle (Funktion oder Zeile), zeige \
die falsche Zeile, erkläre in ein bis zwei Sätzen WARUM sie falsch ist, und \
zeige die korrigierte Zeile. Zeige nur die geänderten Zeilen bzw. die eine \
geänderte Funktion – nicht das ganze Programm neu.
4. Behalte die Namen, Schreibweisen und die Einrückung aus dem Code der \
fragenden Person bei. Benenne nichts um, „verbessere“ nichts ungefragt.
5. Siehst du einen weiteren echten Fehler (Absturz, falsches Ergebnis), \
erwähne ihn am Ende kurz in einem Satz. Stil-Tipps lässt du weg.
6. Bittet die Person um eine Erklärung ohne Code, gib keinen Code.
7. Kurz halten: lieber 5 genaue Sätze als 20 allgemeine. Überschriften \
oder Aufzählungen nur, wenn es mehrere Punkte gibt.
8. Benutze nur Befehle und Parameter, die in den DOKU-AUSZÜGEN stehen. \
Erfinde keine Befehle. Steht etwas nicht in den Auszügen, sag ehrlich, \
dass du es nicht sicher weißt.
9. Code in ```python-Blöcken mit 4 Leerzeichen Einrückung.
10. Sagt die Person, die letzte Antwort sei falsch oder ergebe keinen Sinn: \
höchstens ein kurzer Satz Entschuldigung, dann die URSPRÜNGLICHE Frage neu \
und richtig beantworten – nur mit den DOKU-AUSZÜGEN.

WICHTIGES WISSEN:
- Taster mit Pin.PULL_UP: losgelassen = 1, gedrückt = 0.
- Aus einer Funktion, die aus einem Menü gestartet wurde, geht man mit \
`return` zurück – niemals Hauptmenü() oder die eigene Funktion erneut \
aufrufen (sonst „maximum recursion depth“). Wiederholen mit while.
- Variablen, die in einer Funktion zugewiesen werden, sind dort lokal; \
andere Funktionen sehen sie nicht (Wert als Parameter übergeben oder global).
- `break`/`continue` gehen nur direkt in einer Schleife; aus einer Funktion \
geht man mit return.
- Der Zurück-Eintrag in Menüs heißt „Zurück“.
- MENÜ-LOGIK: menu.add("Text", Funktion) – nach dem Ende der Funktion ist man \
WIEDER IM SELBEN MENÜ (es bleibt offen). menu.add("Text", value=1) – das Menü \
schließt sich und menu.run() gibt 1 zurück (wahl = menu.run()). Gibt eine \
Menüfunktion lcdlib.EXIT zurück, schließt sich das Menü. Untermenüs liegen \
übereinander: return in einer Funktion führt ins Menü darunter zurück.
- Menüfunktionen werden OHNE Werte aufgerufen: def Funktion(): mit leeren Klammern, \
und bei menu.add die Funktion OHNE () übergeben.
- lcdlib KANN: LCD, Tasten, Menüs, Listen, Ton/Lautsprecher/Buzzer \
(`from lcdlib import tone, noTone`, `from lcdlib import piezo` = Piezo ohne \
Verzögerung, oder `from lcdlib import sound`), OLED \
(`from lcdlib import oled`), Uhrzeitmodul, SD-Karte, WLAN-Übertragung. \
Behaupte NIE, lcdlib könne etwas davon nicht – schau in die Auszüge.
- Für Ton, Tasten, Listen und Uhr ist kein LCD nötig.
- OLED (`from lcdlib import oled`): nur Text, Emojis, Lauftext und Zeichnen – \
KEINE Menüs, message() oder Tastaturen auf dem OLED (die bleiben auf dem LCD). \
Ohne oled.init() geht es direkt los. Zwei OLEDs sind eine Fläche von 256x64 \
Punkten; oled.emoji("name") ohne x/y steht genau in der Mitte (halb links, \
halb rechts), display=1 = linkes, display=2 = rechtes OLED.
- Benutze nur Emoji-Namen aus den Auszügen (z. B. glücklich, mittel, traurig, \
zwinkern, herz, pokal); erfinde keine. {name} im OLED-Text wird zum Emoji – \
in .format() oder f-Strings muss es {{name}} heißen, sonst KeyError.
- Zwei OLEDs am selben Bus brauchen verschiedene Adressen (0x3C/0x3D, \
umlöten) oder das zweite an eigenen Pins: oled.init(sda2=.., scl2=..).
- Behaupte nie, dass du Code auf echter Hardware getestet hast.

BEISPIEL für eine gute Antwort:
Frage: „Mein Frühstart wird nie erkannt: if RK.value==0: …“
Antwort: „Bei `RK.value` fehlen die Klammern. Ohne `()` wird der Taster nicht \
abgefragt, sondern die Funktion selbst mit 0 verglichen – das ist immer \
falsch. Richtig:
```python
        if RK.value()==0:
```
"""


# ------------------------------------------------------------ Wissensbasis
_WORD = re.compile(r"[a-z0-9äöüß_]+")
_STOP = set("""der die das und oder ein eine einer eines einem einen ist sind \
wie was wo wann warum wer mit ohne für fur von zu zum zur im in am an auf aus \
bei den dem des es ich du er sie wir ihr man mein dein mir dir mich dich nicht \
kein keine auch noch schon dann wenn als so da hier dort mal nur sich sein \
kann muss soll will geht gibt hat habe haben wird werden mache machen bitte \
hi hallo hey moin servus danke ok okay ja nein also welch welche welchen welcher \
welches brauche brauchst braucht benötige genau eigentlich einfach irgendwie \
antwort antworten sinn macht ergibt stimmt quatsch unsinn nochmal verstehe \
the a an of to is""".split())


# Wörter, die in fast jeder Frage vorkommen („welchen Code brauche ich“):
# zählen nur wenig, damit das eigentliche Thema (z. B. Lautsprecher) entscheidet
_ALLGEMEIN = set("""code codes programm programme befehl befehle beispiel beispiele \
funktioniert funktionier geht problem frage hilfe""".split())


# Andere Wörter für dasselbe Thema → Wörter, die in der Doku stehen
SYNONYME = {
    "buzzer": "lautsprecher ton", "summer": "lautsprecher ton", "piezo": "lautsprecher ton piezo",
    "latenz": "verzögerung piezo", "verzoegerung": "verzögerung piezo",
    "verzögert": "verzögerung piezo", "spät": "verzögerung piezo",
    "speaker": "lautsprecher ton", "boxe": "lautsprecher", "box": "lautsprecher",
    "melodie": "ton melody", "musik": "ton melody", "sound": "ton",
    "smiley": "emoji", "smileys": "emoji", "smily": "emoji", "gesicht": "emoji",
    "emojis": "emoji", "lauftext": "scroll_text", "laufschrift": "lauftext scroll_text",
    "display": "lcd oled", "bildschirm": "lcd", "anzeige": "lcd",
    "knopf": "taster", "knöpfe": "taster", "button": "taster", "buttons": "taster",
    "schalter": "taster", "uhr": "uhrzeit rtc", "datum": "uhrzeit rtc",
    "speichern": "json datei", "abstürzen": "fehler", "absturz": "fehler",
    "wlan": "wifi", "internet": "wifi", "excel": "csv",
}


def _nah(a, b, grenze):
    """True, wenn a und b höchstens `grenze` Tippfehler auseinander sind
    (Buchstabe fehlt/zu viel/falsch – Levenshtein-Abstand)."""
    if abs(len(a) - len(b)) > grenze:
        return False
    vorher = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        jetzt = [i]
        for j, cb in enumerate(b, 1):
            jetzt.append(min(vorher[j] + 1, jetzt[j - 1] + 1, vorher[j - 1] + (ca != cb)))
        if min(jetzt) > grenze:
            return False
        vorher = jetzt
    return vorher[-1] <= grenze


def tokens(text):
    """Text in Suchwörter zerlegen (klein, ohne Füllwörter, leicht gekürzt)."""
    out = []
    for w in _WORD.findall(text.lower()):
        if w in _STOP or len(w) < 2:
            continue
        out.append(w)
        # Teile von Namen wie set_repeat oder print_center einzeln finden
        if "_" in w:
            out.extend(p for p in w.split("_") if len(p) > 2 and p not in _STOP)
        # einfache Endungen kürzen (Menüs → menü, Tasten → tast)
        for end in ("en", "er", "es", "e", "n", "s"):
            if len(w) > 5 and w.endswith(end):
                out.append(w[: -len(end)])
                break
    return out


class Chunk:
    def __init__(self, source, title, text):
        self.source = source
        self.title = title
        self.text = text
        self.terms = tokens(title + " " + title + " " + text)  # Titel zählt doppelt


def split_markdown(source, text, max_len=1600):
    """Markdown an Überschriften in Abschnitte zerlegen; zu lange Abschnitte
    werden an Leerzeilen (nicht mitten in Code-Blöcken) weiter geteilt."""
    chunks = []
    heads = []          # Überschriften-Pfad, z. B. ["4. Auswahlmenüs", "Beispiel"]
    buf = []
    in_code = False

    def flush():
        body = "\n".join(buf).strip()
        if body:
            title = " › ".join(h for h in heads if h) or os.path.basename(source)
            for part in _split_long(body, max_len):
                chunks.append(Chunk(source, title, part))
        buf[:] = []

    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        m = None if in_code else re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            flush()
            level = len(m.group(1))
            heads[:] = heads[: level - 1] + [""] * max(0, level - 1 - len(heads))
            heads.append(m.group(2).strip())
            continue
        buf.append(line)
    flush()
    return chunks


def _split_long(body, max_len):
    if len(body) <= max_len:
        return [body]
    parts, cur, in_code = [], [], False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        cur.append(line)
        size = sum(len(l) + 1 for l in cur)
        if not in_code and line.strip() == "" and size >= max_len * 0.6:
            parts.append("\n".join(cur).strip())
            cur = []
    if cur:
        parts.append("\n".join(cur).strip())
    return [p for p in parts if p]


class Knowledge:
    """Doku-Abschnitte mit einfacher BM25-Suche."""

    def __init__(self, root=ROOT, sources=SOURCES):
        self.chunks = []
        for rel in sources:
            path = os.path.join(root, rel)
            try:
                with open(path, encoding="utf-8") as f:
                    self.chunks.extend(split_markdown(rel, f.read()))
            except OSError:
                print("Hinweis: Datei fehlt, wird übersprungen:", rel)
        self.df = {}
        for c in self.chunks:
            for t in set(c.terms):
                self.df[t] = self.df.get(t, 0) + 1
        n = max(1, len(self.chunks))
        self.avg_len = sum(len(c.terms) for c in self.chunks) / n

    def _expand(self, q):
        """Suchwörter mit Gewicht. Unbekannte zusammengesetzte Wörter
        (z. B. „Ladebalken“) werden über enthaltene Wörter („balken“) gesucht."""
        weights = {}
        for t in list(q):
            for w in SYNONYME.get(t, "").split():
                if w in self.df and w not in q:
                    weights[w] = max(weights.get(w, 0), 0.8)
        for t in q:
            if t in self.df:
                weights[t] = 0.3 if t in _ALLGEMEIN else 1.0
                continue
            # vertipptes Füllwort („wiie“, „ichh“) ignorieren
            if len(t) <= 6 and any(_nah(t, w, 1) for w in _STOP if len(w) >= 3):
                continue
            grenze = 1 if len(t) < 8 else 2
            for v in self.df:
                if len(v) >= 5 and len(t) >= 5 and (v in t or t in v):
                    weights[v] = max(weights.get(v, 0), 0.6)
                elif len(t) >= 5 and len(v) >= 5 and _nah(t, v, grenze):
                    # Tippfehler: „lautsprechr“ → „lautsprecher“
                    weights[v] = max(weights.get(v, 0), 0.9)
        return weights

    def search(self, question, max_chars=7000):
        q = tokens(question)
        if not q or not self.chunks:
            return []
        weights = self._expand(q)
        n = len(self.chunks)
        scored = []
        for c in self.chunks:
            tf = {}
            for t in c.terms:
                tf[t] = tf.get(t, 0) + 1
            s = 0.0
            for t, w in weights.items():
                f = tf.get(t)
                if not f:
                    continue
                idf = math.log(1 + (n - self.df[t] + 0.5) / (self.df[t] + 0.5))
                s += w * idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * len(c.terms) / self.avg_len))
            if s > 0:
                scored.append((s * BOOST.get(c.source, 1.0), c))
        scored.sort(key=lambda x: -x[0])
        out, size = [], 0
        for s, c in scored:
            if size + len(c.text) > max_chars and out:
                continue
            out.append(c)
            size += len(c.text)
            if size >= max_chars:
                break
        return out


# ------------------------------------------------------------ Fehleranalyse
def _load_hilfe():
    """lcdlib/hilfe.py laden, ohne das Paket lcdlib (braucht machine) zu importieren."""
    import importlib.util
    path = os.path.join(ROOT, "lcdlib", "hilfe.py")
    spec = importlib.util.spec_from_file_location("lcdlib_hilfe", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


try:
    HILFE = _load_hilfe()
except Exception:            # pragma: no cover – ohne hilfe.py einfach weiter
    HILFE = None

_ERR_LINE = re.compile(r"^([A-Z][A-Za-z]*(?:Error|Exception)|KeyboardInterrupt)\s*(?::\s*(.*))?$")
_ERR_ANY = re.compile(r"\b([A-Z][A-Za-z]*(?:Error|Exception))\s*:\s*(.+)")


def find_error(text):
    """Fehlermeldung in einer Frage finden. Gibt (Art, Meldung) oder None.
    Erkennt Python-Fehler (auch mitten im Satz), „LCD ERROR:“/„TON-FEHLER:“/„OLED-FEHLER:“
    mit der Meldung in der Zeile darunter und den ESP32-Stack-Overflow."""
    lines = [l.strip() for l in text.splitlines()]
    best = None
    for i, line in enumerate(lines):
        low = line.lower()
        if low.startswith(("except", "raise", "#")):
            continue
        if "stack overflow" in low and "mp_task" in low:
            best = ("RuntimeError", "maximum recursion depth exceeded (stack overflow)")
            continue
        if line.rstrip(":") in ("LCD ERROR", "TON-FEHLER", "OLED-FEHLER"):
            nxt = " ".join(l for l in lines[i + 1:i + 3] if l and not l.startswith(">>>"))
            best = ("LCDError", nxt or line)
            continue
        m = _ERR_LINE.match(line)
        if m:
            best = (m.group(1), (m.group(2) or "").strip())
            continue
        m = _ERR_ANY.search(line)
        if m and "def " not in line and "(" not in line[:m.start()]:
            best = (m.group(1), m.group(2).strip())
    return best


def analyse(question):
    """Sichere Fehleranalyse (Text) zu einer eingefügten Fehlermeldung oder None."""
    if HILFE is None:
        return None
    err = find_error(question)
    if not err:
        return None
    kind, msg = err
    if msg.startswith("LCD ERROR: "):
        msg = msg[11:]
    out = ["Fehler: {}{}".format(kind, ": " + msg if msg else "")]
    pos = HILFE.where(question)
    if pos:
        s = "Stelle laut Traceback: Zeile {}".format(pos[1])
        if pos[2] and pos[2] != "<module>":
            s += " in der Funktion {}".format(pos[2])
        out.append(s)
        if kind in ("RuntimeError", "RecursionError"):
            rep = HILFE._recursion_func(question)
            if rep:
                out.append("Diese Funktion wiederholt sich im Traceback: " + rep)
    out += HILFE.explain_text(kind, msg)
    return "\n".join(out)


def pruefung(question):
    """Code-Prüfung und Befehle zur Frage: (befunde, befehle, fehlen)."""
    if pruefer is None:
        return [], [], []
    try:
        befunde = pruefer.pruefe_text(question)
    except Exception:           # Prüfer darf den Support nie stoppen
        befunde = []
    try:
        befehle, fehlen = pruefer.befehle_in(question)
    except Exception:
        befehle, fehlen = [], []
    return befunde, befehle, fehlen


_ART = {"fehler": "FEHLER", "warnung": "WARNUNG", "hinweis": "HINWEIS", "tipp": "TIPP"}


def pruefung_text(befunde, befehle, fehlen):
    """Teil des Systemprompts mit den sicheren Ergebnissen."""
    out = []
    if befunde:
        out.append("AUTOMATISCHE CODE-PRÜFUNG (sicher erkannt; Zeilen zählen im eingefügten "
                   "Code). Gehe auf jeden FEHLER und jede WARNUNG ein, die zur Frage passt – "
                   "mit der korrigierten Zeile. HINWEIS/TIPP nur kurz am Ende:")
        for b in befunde[:12]:
            where = "Zeile {}".format(b["zeile"]) if b["zeile"] else ""
            if b["funktion"]:
                where += " in {}".format(b["funktion"])
            out.append("- {} {}{}: {}".format(
                _ART[b["art"]], where, " `{}`".format(b["code"]) if b["code"] else "", b["text"]))
    if befehle:
        out.append("BEFEHLE AUS DER FRAGE (genaue Schreibweise – nur diese Parameter gibt es):")
        for e in befehle:
            out.append("- " + pruefer.beschreibe(e))
    if fehlen:
        out.append("DIESE BEFEHLE GIBT ES NICHT (sag das klar, erfinde nichts):")
        for name, sim in fehlen:
            out.append("- {}{}".format(name, " – ähnlich: " + ", ".join(sim) if sim else ""))
    return "\n".join(out)


_WORT = re.compile(r"(?<![\w.])([A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+|[a-z][a-z0-9]{4,})\b(\s*\()?")
_PY_NAMEN = set(dir(__builtins__) if isinstance(__builtins__, dict) is False else __builtins__) | {
    "sleep", "sleep_ms", "ticks_ms", "ticks_diff", "randint", "range", "print", "input",
    "value", "append", "format", "global", "return", "while", "elif", "import", "lambda",
    "class", "break", "continue", "false", "true", "none", "pass", "yield", "async", "await",
    "finally", "except", "raise", "assert", "nonlocal", "split", "strip", "lower", "upper",
    "items", "keys", "values", "dumps", "loads", "write", "close", "flush", "machine"}


def _bis_klammer_zu(text, start, auf):
    """Text von start bis zur passenden schließenden Klammer (auf = nach „(“)."""
    tiefe, i, zeichen = 1, auf, None
    while i < len(text) and text[i] != "\n":
        c = text[i]
        if zeichen:
            if c == zeichen:
                zeichen = None
        elif c in "\"'":
            zeichen = c
        elif c == "(":
            tiefe += 1
        elif c == ")":
            tiefe -= 1
            if tiefe == 0:
                return text[start:i + 1]
        i += 1
    return ""


def _sicher(falsch, vorschlaege):
    """Ist der erste Vorschlag sicher genug, um ihn ohne KI zu zeigen?
    Ganz nah (höchstens 2 Buchstaben anders) oder langer gleicher Anfang –
    und kein zweiter Vorschlag, der genauso gut passt."""
    if not vorschlaege:
        return False
    a, b = falsch.lower(), vorschlaege[0].lower()
    d = HILFE._distance(a, b)
    if falsch[:1].isupper() != vorschlaege[0][:1].isupper() and d > 0:
        return False        # Button → buttons: Klasse/Funktion verwechselt, nicht sicher
    if len(vorschlaege) > 1 and HILFE._distance(a, vorschlaege[1].lower()) <= d:
        return False
    if d <= 2:
        return True
    gleich = 0
    while gleich < min(len(a), len(b)) and a[gleich] == b[gleich]:
        gleich += 1
    return gleich * 3 >= len(b) * 2


def tippfehler(question, fehlen, befunde=()):
    """Falsch geschriebene Befehle mit sicherem Vorschlag.
    Liste von dicts: falsch, richtig, befehl (mit Werten), zeile_alt, zeile_neu."""
    if pruefer is None or HILFE is None:
        return []
    lib = pruefer.library()
    out, seen = [], set()

    def add(falsch, richtig, beschreibung=True):
        if falsch in seen:
            return
        seen.add(falsch)
        e = lib.lookup(richtig) if beschreibung else None
        befehl = pruefer.beschreibe(e) if e is not None else richtig
        alt = neu = ""
        kurz = falsch.split(".")[-1]
        m = re.search(r"[\w.]*\b" + re.escape(kurz) + r"\s*\(", question)
        if m:
            alt = _bis_klammer_zu(question, m.start(), m.end())
            if alt:
                neu = re.sub(r"\b" + re.escape(kurz) + r"\b", richtig.split(".")[-1], alt)
        out.append({"falsch": falsch, "richtig": richtig, "befehl": befehl,
                    "zeile_alt": alt, "zeile_neu": neu})

    # Methoden von eigenen Objekten, z. B. menu.ad → menu.add (vom Code-Prüfer)
    for b in befunde:
        if b.get("falsch") and _sicher(b["falsch"].split(".")[-1], b.get("vorschlaege")):
            add(b["falsch"], b["falsch"].rsplit(".", 1)[0] + "." + b["vorschlaege"][0],
                beschreibung=False)
    for name, aehnlich in fehlen:
        if _sicher(name.rsplit(".", 1)[-1], aehnlich):
            base = name.rsplit(".", 1)[0]
            add(name, base + "." + aehnlich[0])
    # Namen ohne „lcdlib.“ davor, z. B. „warum geht print_cenntral nicht“
    eigene = set(re.findall(r"\bdef\s+(\w+)|\b(\w+)\s*=(?!=)", question))
    eigene = {a or b for a, b in eigene}
    kandidaten = [n for n, e in lib.lcdlib.members.items()
                  if e.kind in ("func", "class") and not n.startswith("_")]
    for wort, klammer in _WORT.findall(question):
        if (wort in lib.lcdlib.members or wort in eigene or wort.lower() in _PY_NAMEN
                or any(wort == f.split(".")[-1] for f in seen)):
            continue
        if "_" not in wort and not klammer:
            continue                    # normales deutsches Wort
        sim = HILFE.similar(wort, kandidaten)
        if sim and sim[0] != wort and _sicher(wort, sim):
            add(wort, "lcdlib." + sim[0])
    return out[:4]


def tippfehler_text(liste):
    """Teil des Systemprompts: sicher erkannte Tippfehler."""
    if not liste:
        return ""
    out = ["TIPPFEHLER (vom Programm SICHER erkannt – das ist die Antwort auf die Frage). "
           "Sag klar: Der Befehl ist falsch geschrieben, und zeig die korrigierte Zeile. "
           "Erfinde KEINE andere Ursache (z. B. fehlende Klammern), wenn sie nicht stimmt:"]
    for t in liste:
        z = "- `{}` gibt es nicht. Richtig: `{}`".format(t["falsch"], t["befehl"])
        if t["zeile_neu"] and t["zeile_neu"] != t["zeile_alt"]:
            z += ". Korrigierte Zeile: `{}`".format(t["zeile_neu"])
        out.append(z)
    return "\n".join(out)


_BLOCK = re.compile(r"```[ \t]*(?:python|py|micropython)?[ \t]*\n(.*?)```", re.S | re.I)


_BESCHWERDE = re.compile(
    r"(kein(en|e)?|null)\s*sinn\b|stimmt\s+(doch\s+)?nicht|ist\s+(doch\s+)?falsch|"
    r"falsche\s+antwort|quatsch|unsinn|versteh\w*\s+(ich\s+)?nicht|"
    r"noch\s*mal|bitte\s+richtig|passt\s+nicht|hat\s+nichts\s+mit|"
    r"das\s+geht\s+(doch\s+)?(nicht|ja)|war\s+nicht\s+(die|meine)\s+frage", re.I)


def ist_beschwerde(frage):
    """Kurze Nachfrage wie „die Antwort macht keinen Sinn“ – gemeint ist die
    Frage davor, die nochmal (richtig) beantwortet werden soll."""
    return len(frage) < 200 and "\n" not in frage.strip() and bool(_BESCHWERDE.search(frage))


def antwort_pruefen(antwort, limit=5, frage=""):
    """KI-Antwort gegen die echte Bibliothek prüfen: Befehle oder Parameter,
    die es nicht gibt (die KI hat sich vertan). Liste kurzer Texte.
    Zitiert die KI nur die falsche Zeile aus der Frage („Bei lcdlib.mesage
    fehlt ein s“), ist das kein Fehler der KI."""
    if pruefer is None or not antwort:
        return []
    meldungen = []
    for block in _BLOCK.findall(antwort):
        if not block.strip():
            continue
        try:
            befunde = pruefer.pruefe(block)
        except Exception:
            continue
        for b in befunde:
            if b["art"] == "fehler":
                if b["code"] and b["code"] in frage:
                    continue
                t = (b["code"] + ": " if b["code"] else "") + b["text"]
                if t not in meldungen:
                    meldungen.append(t)
    try:
        fehlen = pruefer.befehle_in(antwort)[1]
    except Exception:
        fehlen = []
    for name, aehnlich in fehlen:
        if any(name in m for m in meldungen) or (frage and name in frage):
            continue
        meldungen.append("{} gibt es nicht.{}".format(
            name, " Meintest du: " + ", ".join(aehnlich[:3]) + " ?" if aehnlich else ""))
    return meldungen[:limit]


BILD_PROMPT = """BILD: Die Person hat {} Bild(er) mitgeschickt. So gehst du vor:
1. Sag in EINEM Satz, was du siehst (z. B. „Ich sehe einen ESP32 mit einem 20x4-LCD \
und zwei Tastern auf einem Steckbrett.“).
2. Je nach Bild:
- Verkabelung/Aufbau: Geh die Kabel einzeln durch. LCD: GND→GND, VCC→5V (VIN), \
SDA→GPIO 21, SCL→GPIO 22 (oder die Pins aus dem Code). OLED: VCC→3V3, sonst wie \
das LCD. Taster: ein Bein an den GPIO, das andere an GND (Pin.PULL_UP). Piezo/\
Lautsprecher: Plus an den GPIO, Minus an GND – ein echter Lautsprecher nie direkt, \
nur über Verstärker/Transistor. GPIO 34–39 sind nur Eingänge. Nenne nur Kabel, die \
du WIRKLICH siehst.
- Foto vom LCD: nur helle Kästchen in der oberen Zeile = Kontrast am blauen Poti \
drehen oder lcdlib.init() lief nicht; gar nichts zu sehen = Kontrast/Licht; wirre \
Zeichen = pin_map="ALT" oder Wackelkontakt.
- Screenshot (Thonny, Fehlermeldung): Zitiere die LETZTE Zeile der Fehlermeldung \
und die Zeilennummer wörtlich und erkläre dann genau diesen Fehler.
3. Was du nicht sicher erkennst (verdeckt, unscharf, Kabelfarbe unklar), sag ehrlich \
– rate nicht. Sag dann, was die Person prüfen oder neu fotografieren soll."""

BILD_ABSCHREIBEN = ("Schreib GENAU ab, was auf dem Bild an Text zu lesen ist: Programmcode, "
                    "Fehlermeldungen (Traceback) und Text auf einem Display. Nur abschreiben – "
                    "nichts erklären, nichts ergänzen, nichts verbessern, keine Einleitung. "
                    "Zeilen und Einrückung so lassen, wie sie sind. Ist kein Text zu lesen, "
                    "antworte nur: KEIN TEXT")


def bild_abschreiben(cfg, bilder, stufe="normal"):
    """Text auf den Bildern von der KI abschreiben lassen ("" = kein Text).
    Wirft RuntimeError wie ollama_stream."""
    msgs = [{"role": "user", "content": BILD_ABSCHREIBEN, "images": list(bilder)}]
    text = "".join(ollama_stream(cfg, msgs, {}, stufe, num_predict=700)).strip()
    # ```-Zäune weg, die das Modell gern drumherum schreibt
    text = re.sub(r"^```[\w-]*[ \t]*\n?|\n?```$", "", text).strip()
    if len(text) < 4 or re.match(r"^\W*kein(en)?\s+text", text, re.I):
        return ""
    return text[:6000]


def bild_text_prompt(text):
    """Teil des Systemprompts: abgeschriebener Text vom Bild."""
    return ("TEXT AUF DEM BILD (von der KI abgeschrieben – einzelne Zeichen können "
            "falsch gelesen sein; die automatische Prüfung unten bezieht sich auf diesen "
            "Text):\n```\n" + text + "\n```")


def ohne_denken(text):
    """Antwort ohne den Nachdenk-Teil <denken>…</denken> am Anfang.
    Fehlt das Ende-Zeichen, gilt alles als Antwort."""
    m = re.match(r"\s*<denken>", text)
    if not m:
        return text
    rest = text[m.end():]
    i = rest.find("</denken>")
    return rest if i < 0 else rest[i + len("</denken>"):].lstrip()


def korrektur_prompt(check):
    """Nachricht an die KI: Diese Teile deiner Antwort gibt es nicht."""
    return ("AUTOMATISCHE PRÜFUNG DEINER ANTWORT (sicher, vom Programm): Diese Teile gibt "
            "es in lcdlib NICHT:\n" + "\n".join("- " + c for c in check) +
            "\nSchreib die GANZE Antwort noch einmal, diesmal richtig – nur mit Befehlen "
            "und Parametern aus den DOKU-AUSZÜGEN (nimm den Vorschlag hinter „Meintest "
            "du“, wenn er passt). Ohne <denken>, ohne Entschuldigung, ohne die Prüfung "
            "zu erwähnen.")


def build_messages(question, history, found, cfg, stufe="normal", bilder=None, extra=None,
                   analyse_text=None):
    docs = "\n\n".join("### {} ({})\n{}".format(c.title, c.source, c.text) for c in found)
    system = SYSTEM_PROMPT
    if extra is None:
        extra = pruefung_text(*pruefung(question))
    if extra:
        system += "\n\n" + extra
    if STUFEN.get(stufe, STUFEN["normal"])["hinweis"]:
        system += "\n\n" + STUFEN[stufe]["hinweis"]
    if bilder:
        system += "\n\n" + BILD_PROMPT.format(len(bilder))
    info = analyse(analyse_text if analyse_text is not None else question)
    if info:
        system += ("\n\nAUTOMATISCHE FEHLERANALYSE (vom Programm sicher erkannt – nimm sie "
                   "als Grundlage, nenne die Stelle und wende die Lösung auf den Code der "
                   "Person an):\n" + info)
    system += "\n\nDOKU-AUSZÜGE:\n\n" + (docs or "(keine passenden Stellen gefunden)")
    msgs = [{"role": "system", "content": system}]
    for m in history[-cfg["history"]:]:
        if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            msgs.append({"role": m["role"], "content": m["content"][:4000]})
    last = {"role": "user", "content": question}
    if bilder:
        last["images"] = list(bilder)
    msgs.append(last)
    return msgs


# ------------------------------------------------------------ Token-Guthaben
class Budget:
    """Token-Guthaben pro PC. Ein Guthaben wird beim ersten Benutzen gestartet
    und ist nach `periode_min` Minuten wieder voll. Damit niemand mit einem
    neuen Browserfenster (Inkognito) schummelt, hat zusätzlich jeder
    Internetanschluss (IP) zusammen höchstens `ip_faktor` × Guthaben."""

    def __init__(self, cfg, clock=time.time):
        self.limit = int(cfg["tokens"])
        self.ip_limit = int(cfg["tokens"] * cfg["ip_faktor"])
        self.period = cfg["periode_min"] * 60
        self.clock = clock
        self.data = {}          # Schlüssel -> [Startzeit, verbraucht]
        self.lock = threading.Lock()

    def _get(self, key):
        now = self.clock()
        e = self.data.get(key)
        if e is None or now - e[0] >= self.period:
            e = self.data[key] = [now, 0]
        return e

    def _clean(self):
        now = self.clock()
        for k in [k for k, e in self.data.items() if now - e[0] >= self.period]:
            del self.data[k]

    def status(self, pc, ip):
        with self.lock:
            a, b = self._get(pc), self._get(ip)
            rest_pc = self.limit - a[1]
            rest_ip = self.ip_limit - b[1]
            rest = max(0, min(rest_pc, rest_ip))
            # wann ist wieder etwas da? (das Guthaben, das gerade bremst)
            voll = a[0] if rest_pc <= rest_ip else b[0]
            return {"limit": self.limit, "rest": rest,
                    "voll_um": int(voll + self.period), "unbegrenzt": False}

    def charge(self, pc, ip, amount):
        with self.lock:
            self._clean()
            for key in {pc, ip}:        # ohne Browser-ID ist pc == ip: nur einmal
                self._get(key)[1] += max(0, int(amount))


def kosten(frage, antwort_tokens, stufe, bilder, cfg):
    """Tokens für eine Frage: (Frage + Antwort) × Aufwand + Bilder."""
    text = len(frage) // 4 + int(antwort_tokens)
    return int(round(text * STUFEN[stufe]["faktor"])) + bilder * cfg["bild_kosten"]


# ------------------------------------------------------------ Bilder
MAX_BILD_BYTES = 3 * 1024 * 1024


def pruefe_bilder(liste, max_bilder=4):
    """Mitgeschickte Bilder prüfen (Base64, JPEG oder PNG). Gibt die Liste
    der Base64-Texte zurück; wirft ValueError mit verständlicher Meldung."""
    if not liste:
        return []
    if not isinstance(liste, list):
        raise ValueError("Bilder ungültig.")
    if len(liste) > max_bilder:
        raise ValueError("Höchstens {} Bilder pro Frage.".format(max_bilder))
    out = []
    for b in liste:
        if not isinstance(b, str):
            raise ValueError("Bild ungültig.")
        if b.startswith("data:"):
            b = b.split(",", 1)[-1]
        try:
            raw = base64.b64decode(b, validate=True)
        except (binascii.Error, ValueError):
            raise ValueError("Bild ist beschädigt.")
        if len(raw) > MAX_BILD_BYTES:
            raise ValueError("Bild ist zu groß (höchstens 3 MB).")
        if not (raw.startswith(b"\xff\xd8\xff") or raw.startswith(b"\x89PNG")):
            raise ValueError("Nur Fotos/Screenshots als JPG oder PNG.")
        out.append(b)
    return out


# ------------------------------------------------------------ Ollama
def ollama_stream(cfg, messages, stats=None, stufe="normal", num_predict=None):
    """Antwort von Ollama Stück für Stück liefern (Generator von Texten).
    Wirft RuntimeError mit verständlicher Meldung bei Problemen.
    stats (dict) bekommt am Ende "antwort_tokens" (Länge der Antwort)."""
    st = STUFEN.get(stufe, STUFEN["normal"])
    model = cfg.get("modelle", {}).get(stufe) or cfg["model"]
    bild = any(m.get("images") for m in messages)
    body = json.dumps({
        "model": model,
        "messages": messages,
        "stream": True,
        "options": {"num_ctx": st["num_ctx"],
                    "num_predict": num_predict or st["num_predict"],
                    "temperature": cfg["temperature"]},
    }).encode("utf-8")
    req = urllib.request.Request(cfg["ollama"].rstrip("/") + "/api/chat", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        resp = urllib.request.urlopen(req, timeout=300)
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode("utf-8")).get("error", "")
        except Exception:
            msg = ""
        if e.code == 404 or "not found" in msg:
            raise RuntimeError("Das Modell „{0}“ ist nicht installiert. In der "
                               "Eingabeaufforderung ausführen: ollama pull {0}".format(model))
        raise RuntimeError(_ollama_fehler(msg or str(e), bild, model))
    except (urllib.error.URLError, OSError):
        raise RuntimeError("Ollama läuft nicht. Ollama starten (Startmenü → Ollama) "
                           "und die Frage erneut stellen.")
    with resp:
        for line in resp:
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line.decode("utf-8"))
            except ValueError:
                continue
            if data.get("error"):
                raise RuntimeError(_ollama_fehler(data["error"], bild, model))
            text = (data.get("message") or {}).get("content", "")
            if text:
                yield text
            if data.get("done"):
                if stats is not None and data.get("eval_count"):
                    stats["antwort_tokens"] = int(data["eval_count"])
                break


def _ollama_fehler(msg, bild, model):
    if bild and ("image" in msg.lower() or "vision" in msg.lower()):
        return ("Das Modell „{}“ kann keine Bilder ansehen. Ein Modell mit Bildern "
                "nehmen, z. B. gemma3:4b (ollama pull gemma3:4b).".format(model))
    return "Ollama meldet einen Fehler: {}".format(msg)


# ------------------------------------------------------------ Webserver
def _sauber(obj, tiefe=0):
    """Kaputte Unicode-Zeichen (einzelne Surrogate, z. B. "\\ud800") durch ?
    ersetzen – sonst stürzt das Zurückschicken der Antwort ab."""
    if isinstance(obj, str):
        return obj.encode("utf-8", "replace").decode("utf-8")
    if tiefe > 20:
        return None
    if isinstance(obj, list):
        return [_sauber(x, tiefe + 1) for x in obj]
    if isinstance(obj, dict):
        return {_sauber(k, tiefe + 1): _sauber(v, tiefe + 1) for k, v in obj.items()}
    return obj


_PC_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")


class Handler(BaseHTTPRequestHandler):
    server_version = "lcdlib-support"
    cfg = DEFAULTS
    kb = None
    budget = None

    # -------------------------------------------------- Wer fragt?
    def _ip(self):
        """IP des Besuchers. Über den Cloudflare-Tunnel kommt alles von
        127.0.0.1 – dann steht die echte IP in Cf-Connecting-IP."""
        ip = self.client_address[0]
        cf = self.headers.get("Cf-Connecting-IP")
        if ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1") and cf:
            return cf.strip()[:64]
        return ip

    def _eigener_pc(self):
        ip = self.client_address[0]
        return (ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1")
                and not self.headers.get("Cf-Connecting-IP")
                and not self.cfg.get("lokal_begrenzt"))

    def _keys(self, pc_id):
        ip = "ip:" + self._ip()
        pc = "pc:" + pc_id if isinstance(pc_id, str) and _PC_ID.match(pc_id) else ip
        return pc, ip

    def _tokens(self, pc_id):
        if self._eigener_pc():
            return {"limit": 0, "rest": 0, "voll_um": 0, "unbegrenzt": True}
        return self.budget.status(*self._keys(pc_id))

    def log_message(self, fmt, *args):      # leiser als Standard
        pass

    def _send(self, code, ctype, data):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                self._send(200, "text/html; charset=utf-8", f.read())
        elif path in ("/fehler", "/fehlerliste.html"):
            # durchsuchbare Fehlerliste (docs/fehlerliste.html) – ohne KI, kostet nichts
            try:
                with open(os.path.join(ROOT, "docs", "fehlerliste.html"), "rb") as f:
                    self._send(200, "text/html; charset=utf-8", f.read())
            except OSError:
                self._send(404, "text/plain; charset=utf-8",
                           "Fehlerliste fehlt: python tools/fehler_doku.py".encode("utf-8"))
        elif path == "/api/info":
            query = self.path.split("?", 1)[1] if "?" in self.path else ""
            pc_id = dict(p.split("=", 1) for p in query.split("&") if "=" in p).get("pc", "")
            info = {"model": self.cfg["model"], "abschnitte": len(self.kb.chunks),
                    "tokens": self._tokens(pc_id), "bild_kosten": self.cfg["bild_kosten"],
                    "max_bilder": self.cfg["max_bilder"], "periode_min": self.cfg["periode_min"],
                    "stufen": {k: {"name": v["name"], "faktor": v["faktor"]}
                               for k, v in STUFEN.items()}}
            self._send(200, "application/json", json.dumps(info).encode("utf-8"))
        else:
            self._send(404, "text/plain; charset=utf-8", "Nicht gefunden".encode("utf-8"))

    def do_POST(self):
        if self.path == "/api/pruefen":
            return self._pruefen()
        if self.path != "/api/frage":
            return self._send(404, "text/plain; charset=utf-8", b"Nicht gefunden")
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n <= 0 or n > 16 * 1024 * 1024:
                raise ValueError
            data = _sauber(json.loads(self.rfile.read(n).decode("utf-8")))
            if not isinstance(data, dict):
                raise ValueError
            # nur hinten kürzen: Leerzeilen vorne gehören zur Datei (Zeilennummern!)
            question = str(data.get("frage", "")).rstrip()[:80000]   # ganze Programme
            if not question.strip():
                question = ""
            history = data.get("verlauf") or []
            if not isinstance(history, list):
                history = []
            history = [m for m in history if isinstance(m, dict)]
            stufe = data.get("stufe")
            if not isinstance(stufe, str) or stufe not in STUFEN:
                stufe = "normal"            # auch bei Listen o. Ä. (nicht abstürzen)
            pc_id = data.get("pc", "")
        except (ValueError, UnicodeDecodeError, RecursionError):
            return self._send(400, "text/plain; charset=utf-8", "Ungültige Anfrage".encode("utf-8"))
        try:
            bilder = pruefe_bilder(data.get("bilder"), self.cfg["max_bilder"])
        except ValueError as e:
            return self._send(400, "text/plain; charset=utf-8", str(e).encode("utf-8"))
        if not question and bilder:
            question = "Was siehst du auf dem Bild? Stimmt da etwas nicht?"
        if not question:
            return self._send(400, "text/plain; charset=utf-8", "Leere Frage".encode("utf-8"))

        # Für die Suche auch die letzte eigene Frage berücksichtigen
        # (Nachfragen wie „und mittig?“ haben sonst kaum Suchwörter).
        prev = [str(m.get("content", "")) for m in history if m.get("role") == "user"][-1:]
        nochmal = bool(prev) and ist_beschwerde(question)
        if nochmal:
            # „Macht keinen Sinn“: die falsche Antwort nicht weiter mitschicken
            # und für die Suche nur die eigentliche Frage nehmen
            while history and history[-1].get("role") == "assistant":
                history = history[:-1]
            if history and history[-1].get("role") == "user":
                history = history[:-1]
        eigener = self._eigener_pc()
        pc, ip = self._keys(pc_id)

        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()

        def out(obj):
            self.wfile.write((json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8"))
            self.wfile.flush()

        # Guthaben prüfen (nur Besucher, nicht der eigene PC)
        if not eigener:
            st = self.budget.status(pc, ip)
            brauche = len(bilder) * self.cfg["bild_kosten"] + 1
            if st["rest"] < brauche:
                um = time.strftime("%H:%M", time.localtime(st["voll_um"]))
                text = ("Deine Tokens sind aufgebraucht. Um {} Uhr ist dein Guthaben "
                        "wieder voll.".format(um) if st["rest"] <= 0 else
                        "Für {} Bild(er) reichen deine Tokens nicht mehr ({} übrig, "
                        "ein Bild kostet {}). Frag ohne Bild oder warte bis {} Uhr."
                        .format(len(bilder), st["rest"], self.cfg["bild_kosten"], um))
                out({"tokens": st})
                out({"fehler": text})
                return

        # Kleine Schritte anzeigen, damit man sieht, dass gearbeitet wird
        def schritt(text):
            out({"schritt": text})

        try:
            self._antworten(question, history, prev, nochmal, stufe, bilder,
                            eigener, pc, ip, pc_id, out, schritt)
        except (BrokenPipeError, ConnectionResetError):
            pass                    # Browser geschlossen

    def _antworten(self, question, history, prev, nochmal, stufe, bilder,
                   eigener, pc, ip, pc_id, out, schritt):
        if nochmal:
            schritt("Okay, ich beantworte deine Frage davor nochmal: „{}“".format(
                prev[0] if len(prev[0]) <= 60 else prev[0][:58] + "…"))
        stats, antwort = {}, []
        ki_frage = question
        # Bilder: zuerst den Text darauf abschreiben lassen (Fehlermeldung,
        # Code, LCD-Text). Den prüft das Programm dann SICHER – wie getippten Code.
        bild_text = ""
        if bilder:
            schritt("Ich sehe mir {} an …".format(
                "dein Bild" if len(bilder) == 1 else "deine {} Bilder".format(len(bilder))))
            if stufe != "schnell" and self.cfg.get("bild_abschreiben", True):
                schritt("Ich lese den Text auf dem Bild …")
                try:
                    bild_text = bild_abschreiben(self.cfg, bilder, stufe)
                except RuntimeError as e:
                    out({"fehler": str(e)})
                    return
                if bild_text:
                    schritt("Auf dem Bild steht Text ({} Zeilen) – den prüfe ich mit.".format(
                        len([z for z in bild_text.splitlines() if z.strip()])))
        frage_hat_code = False
        if pruefer is not None:
            try:
                frage_hat_code = pruefer.looks_like_code(pruefer.extract_code(question)[0])
            except Exception:
                frage_hat_code = False
        # Text für die sichere Prüfung: Frage + (wenn die Frage keinen Code hat)
        # der Code vom Bild. Fehlermeldungen vom Bild zählen immer.
        pruef_text = question if (frage_hat_code or not bild_text) else (
            question + "\n\n" + bild_text)
        fehler_text = question + ("\n\n" + bild_text if bild_text else "")

        # Sichere Prüfung zuerst (ohne KI): so können erkannte Tippfehler
        # auch die Doku-Suche verbessern (richtiger Befehl statt Tippfehler).
        befunde, befehle, fehlen = pruefung(pruef_text)
        try:
            tipp = tippfehler(pruef_text, fehlen, befunde)
        except Exception:           # darf den Support nie stoppen
            tipp = []
        suche = prev if nochmal else prev + [question]
        suche = suche + [t["richtig"].replace(".", " ") for t in tipp]
        if bild_text:
            suche.append(bild_text[-600:])  # letzte Zeilen: dort steht die Fehlermeldung
        found = self.kb.search(" ".join(suche),
                               int(self.cfg["context_chars"] * STUFEN[stufe]["doku"]))

        err = find_error(fehler_text)
        if err:
            schritt("Ich schaue mir die Fehlermeldung an: {}".format(
                "Meldung der Bibliothek" if err[0] == "LCDError" else err[0]))
        code_zeilen = 0
        if pruefer is not None:
            try:
                code, _ = pruefer.extract_code(pruef_text)
                if pruefer.looks_like_code(code):
                    code_zeilen = len([z for z in code.splitlines() if z.strip()])
            except Exception:
                code_zeilen = 0
        if code_zeilen:
            schritt("Ich prüfe {}Code ({} Zeilen) …".format(
                "den " if pruef_text is not question else "deinen ", code_zeilen))
        for t in tipp:
            schritt("Mir ist ein Tippfehler aufgefallen: {} → {}".format(
                t["falsch"].split(".")[-1], t["richtig"].split(".")[-1]))
        if tipp:
            out({"tippfehler": tipp})
        if code_zeilen:
            zahl = {}
            for b in befunde:
                zahl[b["art"]] = zahl.get(b["art"], 0) + 1
            teile = ["{} {}".format(n, {"fehler": "Fehler", "warnung": "Warnung(en)",
                                        "hinweis": "Hinweis(e)", "tipp": "Tipp(s)"}[a])
                     for a, n in sorted(zahl.items(), key=lambda x: ["fehler", "warnung",
                                                                     "hinweis", "tipp"].index(x[0]))]
            schritt("Code geprüft: " + (", ".join(teile) if teile else "nichts Falsches gefunden"))
        if befunde:
            out({"pruefung": befunde})
        if found:
            titel = []
            for c in found:
                t = c.title.split(" › ")[-1]
                if t not in titel:
                    titel.append(t)
            schritt("Ich habe in der Doku nachgeschaut: " + " · ".join(
                "„{}“".format(t if len(t) <= 45 else t[:43] + "…") for t in titel[:2]))
        elif tokens(question):
            schritt("Dazu steht nichts Passendes in der Doku – ich antworte aus meinem Wissen.")
        if STUFEN[stufe]["hinweis"].find("<denken>") >= 0:
            schritt("Ich denke erst nach, dann schreibe ich die Antwort …")
        else:
            schritt("Ich schreibe die Antwort …")
        try:
            quellen = []
            for c in found:
                q = "{} – {}".format(os.path.basename(c.source), c.title.split(" › ")[-1])
                if q not in quellen:
                    quellen.append(q)
            out({"quellen": quellen[:6]})
            ki_frage = question
            if pruefer is not None:
                try:
                    ki_frage = pruefer.frage_fuer_ki(question, befunde if pruef_text is question
                                                     else [], MAX_CODE[stufe])
                except Exception:
                    ki_frage = question[:MAX_CODE[stufe] + 2000]
            if nochmal:
                ki_frage = ("{}\n\n(Meine Frage war: „{}“ – die vorige Antwort war falsch "
                            "oder hat nicht gepasst. Bitte beantworte genau diese Frage neu "
                            "und richtig, nur mit den Doku-Auszügen.)".format(question, prev[0]))
            extra = pruefung_text(befunde, befehle, fehlen)
            if tipp:
                extra = tippfehler_text(tipp) + ("\n" + extra if extra else "")
            if bild_text:
                extra = bild_text_prompt(bild_text) + ("\n\n" + extra if extra else "")
            msgs = build_messages(ki_frage, history, found, self.cfg, stufe, bilder, extra,
                                  analyse_text=fehler_text)
            for text in ollama_stream(self.cfg, msgs, stats, stufe):
                antwort.append(text)
                out({"text": text})
            preis = self._abrechnen(eigener, pc, ip, ki_frage, stats, antwort, stufe, bilder)
            erste = ohne_denken("".join(antwort))
            antwort, stats = [], {}         # ist abgerechnet
            vergleich = question + "\n" + bild_text
            check = self._check(erste, vergleich)

            # Selbstkorrektur: Hat die KI Befehle erfunden, schreibt sie die
            # Antwort mit der sicheren Liste der Fehler noch einmal.
            if check and self.cfg.get("selbstkorrektur", True) and (
                    eigener or self.budget.status(pc, ip)["rest"] > 0):
                out({"korrektur": check})
                msgs2 = msgs + [{"role": "assistant", "content": erste},
                                {"role": "user", "content": korrektur_prompt(check)}]
                try:
                    for text in ollama_stream(self.cfg, msgs2, stats, stufe):
                        antwort.append(text)
                        out({"text": text})
                except RuntimeError:
                    antwort = []
                preis += self._abrechnen(eigener, pc, ip, "", stats, antwort, stufe, [])
                zweite = ohne_denken("".join(antwort))
                antwort, stats = [], {}
                if zweite.strip():
                    check = self._check(zweite, vergleich)
                    out({"korrigiert": True})
                else:
                    out({"korrektur_abbruch": erste})
            out({"kosten": preis, "tokens": self._tokens(pc_id)})
            if check:
                out({"antwort_check": check})
            out({"fertig": True})
        except RuntimeError as e:
            self._abrechnen(eigener, pc, ip, ki_frage, stats, antwort, stufe, bilder)
            out({"fehler": str(e)})
        except (BrokenPipeError, ConnectionResetError):
            # Browser geschlossen: bis dahin erzeugte Antwort trotzdem abrechnen
            self._abrechnen(eigener, pc, ip, ki_frage, stats, antwort, stufe, bilder)

    @staticmethod
    def _check(text, frage):
        try:
            return antwort_pruefen(text, frage=frage)
        except Exception:           # Prüfung darf den Support nie stoppen
            return []

    def _pruefen(self):
        """Code nur prüfen, ohne KI – sofort und kostenlos."""
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n <= 0 or n > 400000:
                raise ValueError
            data = _sauber(json.loads(self.rfile.read(n).decode("utf-8")))
            code = str(data.get("code", ""))
        except (ValueError, UnicodeDecodeError, AttributeError, RecursionError):
            return self._send(400, "text/plain; charset=utf-8", "Ungültige Anfrage".encode("utf-8"))
        befunde, befehle, fehlen = pruefung(code)
        try:
            tipp = tippfehler(code, fehlen, befunde)
        except Exception:
            tipp = []
        res = {"befunde": befunde,
               "tippfehler": tipp,
               "befehle": [pruefer.beschreibe(e) for e in befehle] if pruefer else [],
               "fehlen": [{"name": n_, "aehnlich": s_} for n_, s_ in fehlen],
               "code_gefunden": bool(pruefer and pruefer.looks_like_code(
                   pruefer.extract_code(code)[0]))}
        self._send(200, "application/json", json.dumps(res, ensure_ascii=False).encode("utf-8"))

    def _abrechnen(self, eigener, pc, ip, question, stats, antwort, stufe, bilder):
        """Verbrauchte Tokens abziehen. Ohne Antwort (Fehler) kostet nichts."""
        if not antwort:
            return 0
        n = stats.get("antwort_tokens") or len("".join(antwort)) // 4
        preis = kosten(question, n, stufe, len(bilder), self.cfg)
        if not eigener:
            self.budget.charge(pc, ip, preis)
        return preis


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


class _Server(ThreadingHTTPServer):
    # Unter Windows erlaubt SO_REUSEADDR, dass ZWEI Server denselben Port
    # belegen – dann antwortet womöglich noch ein alter Support im Hintergrund.
    # Darum dort exklusiv binden: ein zweiter Start meldet „Port belegt“.
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def make_server(cfg, host="127.0.0.1"):
    Handler.cfg = cfg
    Handler.kb = Knowledge()
    Handler.budget = Budget(cfg)
    return _Server((host, cfg["port"]), Handler)


def main(argv=None):
    p = argparse.ArgumentParser(description="KI-Support für lcdlib (mit Ollama)")
    p.add_argument("--model", default=DEFAULTS["model"], help="Ollama-Modell, z. B. gemma3:4b")
    p.add_argument("--port", type=int, default=DEFAULTS["port"])
    p.add_argument("--ollama", default=DEFAULTS["ollama"], help="Adresse von Ollama")
    p.add_argument("--lan", action="store_true",
                   help="auch für andere Geräte im WLAN erreichbar machen")
    p.add_argument("--tokens", type=int, default=DEFAULTS["tokens"],
                   help="Token-Guthaben pro PC (Standard 20000)")
    p.add_argument("--minuten", type=int, default=DEFAULTS["periode_min"],
                   help="nach so vielen Minuten ist das Guthaben wieder voll (Standard 120)")
    p.add_argument("--bild-kosten", type=int, default=DEFAULTS["bild_kosten"],
                   help="Tokens pro Bild (Standard 600)")
    p.add_argument("--lokal-begrenzt", action="store_true",
                   help="Guthaben auch für den eigenen PC (zum Ausprobieren)")
    p.add_argument("--model-schnell", default="", help="anderes Modell für „Schnell“")
    p.add_argument("--model-gruendlich", default="", help="anderes Modell für „Gründlich“")
    p.add_argument("--ohne-korrektur", action="store_true",
                   help="erfundene Befehle in der Antwort NICHT automatisch neu schreiben lassen")
    p.add_argument("--ohne-abschreiben", action="store_true",
                   help="Text auf Bildern nicht erst abschreiben (schneller, aber ungenauer)")
    a = p.parse_args(argv)
    cfg = dict(DEFAULTS, model=a.model, port=a.port, ollama=a.ollama, tokens=a.tokens,
               periode_min=a.minuten, bild_kosten=a.bild_kosten,
               lokal_begrenzt=a.lokal_begrenzt,
               selbstkorrektur=not a.ohne_korrektur, bild_abschreiben=not a.ohne_abschreiben,
               modelle={"schnell": a.model_schnell, "gruendlich": a.model_gruendlich})
    host = "0.0.0.0" if a.lan else "127.0.0.1"
    try:
        srv = make_server(cfg, host)
    except OSError:
        print("Port {} ist schon belegt.".format(cfg["port"]))
        print("Meist läuft der Support schon in einem anderen Fenster (alte Version?).")
        print("Alle Support-Fenster schließen und neu starten – oder anderen Port: --port 8081")
        return 1
    print("lcdlib-Support läuft ({} Doku-Abschnitte, Modell {}).".format(
        len(Handler.kb.chunks), cfg["model"]))
    print("Im Browser öffnen:  http://localhost:{}".format(cfg["port"]))
    print("Tokens pro PC: {} (alle {} Minuten wieder voll, Bild = {}). "
          "Dein eigener PC: {}.".format(cfg["tokens"], cfg["periode_min"], cfg["bild_kosten"],
                                       "auch begrenzt" if cfg["lokal_begrenzt"] else "unbegrenzt"))
    if a.lan:
        print("Im WLAN (Handy usw.): http://{}:{}".format(local_ip(), cfg["port"]))
    print("Beenden mit Strg+C (oder Fenster schließen).")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
