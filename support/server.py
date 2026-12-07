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
# Dann im Browser: http://localhost:8080
#
# Braucht nur Python 3.8+ und Ollama (https://ollama.com). Keine Zusatzpakete.

import argparse
import json
import math
import os
import re
import socket
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

DEFAULTS = {
    "model": "gemma3:4b",
    "ollama": "http://localhost:11434",
    "port": 8080,
    "context_chars": 7000,      # so viel Doku wird pro Frage mitgeschickt
    "history": 6,               # so viele frühere Nachrichten werden mitgeschickt
    "num_ctx": 8192,            # Kontextgröße für Ollama (Tokens)
    "temperature": 0.2,
}

# Diese Dateien bilden das Wissen der KI (relativ zum Projektordner).
SOURCES = [
    "support/wissen.md",
    "docs/FEHLER.md",
    "docs/BEFEHLE.md",
    "docs/ANLEITUNG.md",
    "docs/HARDWARE.md",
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
- Für Ton, Tasten, Listen und Uhr ist kein LCD nötig.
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
the a an of to is""".split())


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
        for t in q:
            if t in self.df:
                weights[t] = 1.0
                continue
            for v in self.df:
                if len(v) >= 5 and len(t) >= 5 and (v in t or t in v):
                    weights[v] = max(weights.get(v, 0), 0.6)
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
    Erkennt Python-Fehler (auch mitten im Satz), „LCD ERROR:“/„TON-FEHLER:“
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
        if line.rstrip(":") in ("LCD ERROR", "TON-FEHLER"):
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


def build_messages(question, history, found, cfg):
    docs = "\n\n".join("### {} ({})\n{}".format(c.title, c.source, c.text) for c in found)
    system = SYSTEM_PROMPT
    info = analyse(question)
    if info:
        system += ("\n\nAUTOMATISCHE FEHLERANALYSE (vom Programm sicher erkannt – nimm sie "
                   "als Grundlage, nenne die Stelle und wende die Lösung auf den Code der "
                   "Person an):\n" + info)
    system += "\n\nDOKU-AUSZÜGE:\n\n" + (docs or "(keine passenden Stellen gefunden)")
    msgs = [{"role": "system", "content": system}]
    for m in history[-cfg["history"]:]:
        if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            msgs.append({"role": m["role"], "content": m["content"][:4000]})
    msgs.append({"role": "user", "content": question})
    return msgs


# ------------------------------------------------------------ Ollama
def ollama_stream(cfg, messages):
    """Antwort von Ollama Stück für Stück liefern (Generator von Texten).
    Wirft RuntimeError mit verständlicher Meldung bei Problemen."""
    body = json.dumps({
        "model": cfg["model"],
        "messages": messages,
        "stream": True,
        "options": {"num_ctx": cfg["num_ctx"], "temperature": cfg["temperature"]},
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
                               "Eingabeaufforderung ausführen: ollama pull {0}".format(cfg["model"]))
        raise RuntimeError("Ollama meldet einen Fehler: {}".format(msg or e))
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
                raise RuntimeError("Ollama meldet einen Fehler: {}".format(data["error"]))
            text = (data.get("message") or {}).get("content", "")
            if text:
                yield text
            if data.get("done"):
                break


# ------------------------------------------------------------ Webserver
class Handler(BaseHTTPRequestHandler):
    server_version = "lcdlib-support"
    cfg = DEFAULTS
    kb = None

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
        elif path == "/api/info":
            info = {"model": self.cfg["model"], "abschnitte": len(self.kb.chunks)}
            self._send(200, "application/json", json.dumps(info).encode("utf-8"))
        else:
            self._send(404, "text/plain; charset=utf-8", "Nicht gefunden".encode("utf-8"))

    def do_POST(self):
        if self.path != "/api/frage":
            return self._send(404, "text/plain; charset=utf-8", b"Nicht gefunden")
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n <= 0 or n > 100000:
                raise ValueError
            data = json.loads(self.rfile.read(n).decode("utf-8"))
            question = str(data.get("frage", "")).strip()[:4000]
            history = data.get("verlauf") or []
            if not isinstance(history, list):
                history = []
        except (ValueError, UnicodeDecodeError):
            return self._send(400, "text/plain; charset=utf-8", "Ungültige Anfrage".encode("utf-8"))
        if not question:
            return self._send(400, "text/plain; charset=utf-8", "Leere Frage".encode("utf-8"))

        # Für die Suche auch die letzte eigene Frage berücksichtigen
        # (Nachfragen wie „und mittig?“ haben sonst kaum Suchwörter).
        prev = [m.get("content", "") for m in history if m.get("role") == "user"][-1:]
        found = self.kb.search(" ".join(prev + [question]), self.cfg["context_chars"])

        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()

        def out(obj):
            self.wfile.write((json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8"))
            self.wfile.flush()

        try:
            quellen = []
            for c in found:
                q = "{} – {}".format(os.path.basename(c.source), c.title.split(" › ")[-1])
                if q not in quellen:
                    quellen.append(q)
            out({"quellen": quellen[:6]})
            for text in ollama_stream(self.cfg, build_messages(question, history, found, self.cfg)):
                out({"text": text})
            out({"fertig": True})
        except RuntimeError as e:
            out({"fehler": str(e)})
        except (BrokenPipeError, ConnectionResetError):
            pass        # Browser hat die Seite geschlossen


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def make_server(cfg, host="127.0.0.1"):
    Handler.cfg = cfg
    Handler.kb = Knowledge()
    return ThreadingHTTPServer((host, cfg["port"]), Handler)


def main(argv=None):
    p = argparse.ArgumentParser(description="KI-Support für lcdlib (mit Ollama)")
    p.add_argument("--model", default=DEFAULTS["model"], help="Ollama-Modell, z. B. gemma3:4b")
    p.add_argument("--port", type=int, default=DEFAULTS["port"])
    p.add_argument("--ollama", default=DEFAULTS["ollama"], help="Adresse von Ollama")
    p.add_argument("--lan", action="store_true",
                   help="auch für andere Geräte im WLAN erreichbar machen")
    a = p.parse_args(argv)
    cfg = dict(DEFAULTS, model=a.model, port=a.port, ollama=a.ollama)
    host = "0.0.0.0" if a.lan else "127.0.0.1"
    try:
        srv = make_server(cfg, host)
    except OSError:
        print("Port {} ist schon belegt. Anderen Port wählen: --port 8081".format(cfg["port"]))
        return 1
    print("lcdlib-Support läuft ({} Doku-Abschnitte, Modell {}).".format(
        len(Handler.kb.chunks), cfg["model"]))
    print("Im Browser öffnen:  http://localhost:{}".format(cfg["port"]))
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
