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
