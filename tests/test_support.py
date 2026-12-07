# Tests: KI-Support-Webseite (support/server.py) mit einem nachgebauten Ollama
import json
import os
import sys
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "support"))
import server as support  # noqa: E402


@pytest.fixture(scope="module")
def kb():
    return support.Knowledge()


def titles(found):
    return " | ".join(c.source + ": " + c.title + " " + c.text[:80] for c in found)


def test_wissensbasis_geladen(kb):
    sources = {c.source for c in kb.chunks}
    assert "support/wissen.md" in sources and "docs/BEFEHLE.md" in sources
    assert len(kb.chunks) > 100
    # Code-Blöcke werden nicht mittendrin zerschnitten
    for c in kb.chunks:
        assert c.text.count("```") % 2 == 0, c.title


@pytest.mark.parametrize("frage, erwartet", [
    ("Wie mache ich ein Menü ohne Zurück?", "Zurück=False"),
    ("maximum recursion depth exceeded", "return"),
    ("LCD ERROR Keine Antwort vom LCD an Adresse 0x27", "scan_i2c"),
    ("wie speichere ich eine variable dauerhaft", "json"),
    ("wie spiele ich einen ton mit tone", "tone("),
    ("taster zeigt immer 1", "GND"),
    ("wie mache ich einen ladebalken", "progress("),
])
def test_suche_findet_passende_stellen(kb, frage, erwartet):
    found = kb.search(frage, 7000)
    assert found
    assert sum(len(c.text) for c in found) <= 7000 + 1600
    assert any(erwartet in c.text for c in found[:4]), titles(found[:4])


def test_nachricht_enthaelt_doku_und_verlauf(kb):
    found = kb.search("menü ohne zurück", 3000)
    hist = [{"role": "user", "content": "alt"}, {"role": "assistant", "content": "antwort"},
            {"role": "system", "content": "böse"}]
    msgs = support.build_messages("Frage?", hist, found, support.DEFAULTS)
    assert msgs[0]["role"] == "system" and "DOKU-AUSZÜGE" in msgs[0]["content"]
    assert [m["role"] for m in msgs[1:]] == ["user", "assistant", "user"]
    assert msgs[-1]["content"] == "Frage?"


# ------------------------------------------------------------ Webserver
class FakeOllama(BaseHTTPRequestHandler):
    seen = []
    model_ok = True

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeOllama.seen.append(body)
        if not FakeOllama.model_ok:
            data = json.dumps({"error": "model 'x' not found"}).encode()
            self.send_response(404)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        for part in ("Nimm ", "`Zurück=False`", "."):
            self.wfile.write((json.dumps({"message": {"content": part}, "done": False}) + "\n").encode())
        self.wfile.write((json.dumps({"done": True}) + "\n").encode())


def start(handler_cls, host="127.0.0.1"):
    srv = ThreadingHTTPServer((host, 0), handler_cls)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


@pytest.fixture
def site():
    ollama = start(FakeOllama)
    cfg = dict(support.DEFAULTS, port=0, ollama="http://127.0.0.1:{}".format(ollama.server_port))
    srv = support.make_server(cfg)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    FakeOllama.seen = []
    FakeOllama.model_ok = True
    yield "http://127.0.0.1:{}".format(srv.server_port), ollama
    srv.shutdown()
    ollama.shutdown()


def ask(url, frage, verlauf=None):
    data = json.dumps({"frage": frage, "verlauf": verlauf or []}).encode()
    req = urllib.request.Request(url + "/api/frage", data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return [json.loads(l) for l in r.read().decode().splitlines() if l.strip()]


def test_webseite_und_info(site):
    url, _ = site
    html = urllib.request.urlopen(url + "/").read().decode()
    assert "lcdlib Support" in html
    info = json.loads(urllib.request.urlopen(url + "/api/info").read())
    assert info["model"] == support.DEFAULTS["model"] and info["abschnitte"] > 100


def test_frage_wird_beantwortet(site):
    url, _ = site
    msgs = ask(url, "Wie mache ich ein Menü ohne Zurück?")
    assert msgs[0]["quellen"]
    assert "".join(m.get("text", "") for m in msgs) == "Nimm `Zurück=False`."
    assert msgs[-1] == {"fertig": True}
    sent = FakeOllama.seen[0]
    assert sent["model"] == support.DEFAULTS["model"] and sent["stream"] is True
    assert "Zurück=False" in sent["messages"][0]["content"]     # Doku-Auszug dabei


def test_modell_fehlt(site):
    url, _ = site
    FakeOllama.model_ok = False
    msgs = ask(url, "Hallo")
    assert "ollama pull" in msgs[-1]["fehler"]


def test_ollama_laeuft_nicht():
    cfg = dict(support.DEFAULTS, ollama="http://127.0.0.1:9")
    with pytest.raises(RuntimeError, match="Ollama läuft nicht"):
        list(support.ollama_stream(cfg, [{"role": "user", "content": "x"}]))


def test_ungueltige_anfragen(site):
    url, _ = site
    for body in (b"kein json", json.dumps({"frage": "  "}).encode()):
        req = urllib.request.Request(url + "/api/frage", data=body)
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req, timeout=5)
        assert e.value.code == 400
    with pytest.raises(urllib.error.HTTPError):
        urllib.request.urlopen(url + "/../server.py")


# ------------------------------------------------------------ Fehleranalyse
TRACEBACK = '''MPY: soft reboot
Traceback (most recent call last):
  File "<stdin>", line 258, in Trainieren
  File "<stdin>", line 221, in Training
  File "<stdin>", line 107, in Reax_Test
TypeError: function takes 1 positional arguments but 0 were given'''


@pytest.mark.parametrize("text,expected", [
    (TRACEBACK, ("TypeError", "function takes 1 positional arguments but 0 were given")),
    ("ich bekomme NameError: name 'Ziet' isn't defined", ("NameError", "name 'Ziet' isn't defined")),
    ("LCD ERROR:\nAdresse 0x27 nicht gefunden.\nKeine I2C-Geräte am Bus",
     ("LCDError", "Adresse 0x27 nicht gefunden. Keine I2C-Geräte am Bus")),
    ("TON-FEHLER:\nTon: Pin fehlt.", ("LCDError", "Ton: Pin fehlt.")),
    ("***ERROR*** A stack overflow in task mp_task has been detected.",
     ("RuntimeError", "maximum recursion depth exceeded (stack overflow)")),
    ("MemoryError: memory allocation failed, allocating 472 bytes",
     ("MemoryError", "memory allocation failed, allocating 472 bytes")),
    ("Traceback (most recent call last):\n  File \"<stdin>\", line 5, in <module>\nKeyboardInterrupt: ",
     ("KeyboardInterrupt", "")),
    ("SyntaxError: 'break'/'continue' outside loop", ("SyntaxError", "'break'/'continue' outside loop")),
])
def test_fehler_in_frage_erkennen(text, expected):
    assert support.find_error(text) == expected


def test_code_mit_except_ist_kein_fehler():
    code = "def f():\n    try:\n        x = 1\n    except OSError:\n        raise ValueError('x')\nwie geht das?"
    assert support.find_error(code) is None
    assert support.analyse("Wie mache ich ein Menü?") is None


def test_analyse_nennt_stelle_und_loesung():
    a = support.analyse(TRACEBACK)
    assert "Zeile 107 in der Funktion Reax_Test" in a
    assert "Sie braucht 1, bekommen hat sie 0." in a and "So behebst du es:" in a


def test_analyse_landet_im_systemprompt(kb):
    msgs = support.build_messages(TRACEBACK, [], kb.search(TRACEBACK), support.DEFAULTS)
    system = msgs[0]["content"]
    assert "AUTOMATISCHE FEHLERANALYSE" in system and "Reax_Test" in system
    assert system.index("FEHLERANALYSE") < system.index("DOKU-AUSZÜGE:\n")
    plain = support.build_messages("Wie geht ein Menü?", [], [], support.DEFAULTS)
    assert "FEHLERANALYSE" not in plain[0]["content"]


def test_jeder_python_fehler_wird_gefunden(kb):
    """Für jede bekannte MicroPython-Meldung liegt die passende Lösung
    aus docs/FEHLER.md unter den ersten drei Suchtreffern."""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    from test_hilfe import MICROPYTHON
    from lcdlib import hilfe
    heads = {r[0]: r[3] for r in hilfe.RULES}
    for kind, msg, rid in MICROPYTHON:
        q = "{}: {}".format(kind, msg) if msg else kind
        found = kb.search(q)
        assert any(heads[rid] in c.title for c in found[:3]), (q, titles(found[:3]))


def test_bibliotheksmeldungen_werden_gefunden(kb):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "fehler_doku", os.path.join(ROOT, "tools", "fehler_doku.py"))
    fd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fd)
    msgs = fd.library_messages()
    hits = 0
    for group, text in msgs:
        first = [l.strip() for l in text.split("\n") if l.strip()][0]
        found = kb.search("LCD ERROR: " + first.replace("…", "x"))
        hits += any(first in c.text for c in found[:3])
    assert hits / len(msgs) >= 0.95, (hits, len(msgs))
