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
    ("wie zeige ich einen smiley auf dem oled", "oled.emoji("),
    ("lauftext über zwei oleds", "scroll_text("),
    ("zwei oled nebeneinander anschließen", "0x3D"),
    ("welche emojis gibt es", "zwinkern"),
    ("oled zeigt streifen am rand", "SH1106"),
    ("oled zwinkern animation", "zwinkern"),
    ("KeyError pokal bei format mit oled emoji", "{{pokal}}"),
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
    parts = ("Nimm ", "`Zurück=False`", ".")
    queue = []          # Antworten nacheinander (danach immer parts)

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
        parts = FakeOllama.queue.pop(0) if FakeOllama.queue else FakeOllama.parts
        for part in parts:
            self.wfile.write((json.dumps({"message": {"content": part}, "done": False}) + "\n").encode())
        self.wfile.write((json.dumps({"done": True, "eval_count": 100}) + "\n").encode())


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
    FakeOllama.parts = ("Nimm ", "`Zurück=False`", ".")
    FakeOllama.queue = []
    yield "http://127.0.0.1:{}".format(srv.server_port), ollama
    srv.shutdown()
    ollama.shutdown()


def ask(url, frage, verlauf=None, headers=None, **extra):
    data = json.dumps(dict({"frage": frage, "verlauf": verlauf or []}, **extra)).encode()
    req = urllib.request.Request(url + "/api/frage", data=data,
                                 headers=dict({"Content-Type": "application/json"}, **(headers or {})))
    with urllib.request.urlopen(req, timeout=10) as r:
        return [json.loads(l) for l in r.read().decode().splitlines() if l.strip()]


def test_webseite_und_info(site):
    url, _ = site
    html = urllib.request.urlopen(url + "/").read().decode()
    assert "lcdlib Support" in html
    info = json.loads(urllib.request.urlopen(url + "/api/info").read())
    assert info["model"] == support.DEFAULTS["model"] and info["abschnitte"] > 100
    assert 'href="/fehler"' in html


def test_fehlerliste_vom_server(site):
    url, _ = site
    html = urllib.request.urlopen(url + "/fehler").read().decode("utf-8")
    assert "lcdlib Fehlerliste" in html and "regelFinden" in html


def test_frage_wird_beantwortet(site):
    url, _ = site
    msgs = ask(url, "Wie mache ich ein Menü ohne Zurück?")
    assert next(m for m in msgs if "quellen" in m)["quellen"]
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
    ("OLED-FEHLER:\nEmoji 'hertz' gibt es nicht.", ("LCDError", "Emoji 'hertz' gibt es nicht.")),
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


# ------------------------------------------------------------ Tokens, Bilder, Aufwand
import base64  # noqa: E402

JPEG = base64.b64encode(b"\xff\xd8\xff\xe0" + b"0" * 100).decode()
PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 100).decode()
BESUCHER = {"Cf-Connecting-IP": "203.0.113.7"}      # kommt über den Cloudflare-Tunnel


class Uhr:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_guthaben_wird_nach_120_minuten_voll():
    uhr = Uhr()
    b = support.Budget(support.DEFAULTS, clock=uhr)
    assert b.status("pc:a", "ip:1")["rest"] == 20000
    b.charge("pc:a", "ip:1", 5000)
    st = b.status("pc:a", "ip:1")
    assert st["rest"] == 15000 and st["voll_um"] == 1000 + 7200
    uhr.t += 7199
    assert b.status("pc:a", "ip:1")["rest"] == 15000
    uhr.t += 2
    assert b.status("pc:a", "ip:1")["rest"] == 20000


def test_guthaben_pro_pc_und_hoechstens_5_mal_pro_anschluss():
    b = support.Budget(support.DEFAULTS, clock=Uhr())
    b.charge("pc:a", "ip:1", 20000)
    assert b.status("pc:a", "ip:1")["rest"] == 0
    assert b.status("pc:b", "ip:1")["rest"] == 20000      # anderer PC, gleiche Schule
    for pc in "bcde":
        b.charge("pc:" + pc, "ip:1", 20000)
    assert b.status("pc:f", "ip:1")["rest"] == 0          # Inkognito-Trick hilft nicht
    assert b.status("pc:f", "ip:2")["rest"] == 20000


def test_ohne_browser_id_nur_einmal_abziehen():
    b = support.Budget(support.DEFAULTS, clock=Uhr())
    b.charge("ip:1", "ip:1", 1000)
    assert b.status("ip:1", "ip:1")["rest"] == 19000


def test_hoeherer_aufwand_kostet_mehr():
    cfg = support.DEFAULTS
    k = [support.kosten("x" * 200, 400, st, 0, cfg) for st in ("schnell", "normal", "gruendlich")]
    assert k[0] < k[1] < k[2]
    assert support.kosten("frage", 0, "schnell", 2, cfg) == 1 + 2 * cfg["bild_kosten"]


def test_ziel_10_bilder_und_30_minuten():
    """Vorgabe: ca. 10 Bilder und ca. 30 Minuten Fragen (≈ 15 normale Antworten)."""
    cfg = support.DEFAULTS
    summe = 10 * cfg["bild_kosten"] + 15 * support.kosten("x" * 200, 450, "normal", 0, cfg)
    assert summe <= cfg["tokens"] < summe * 1.5


def test_bilder_pruefen():
    assert support.pruefe_bilder([JPEG, "data:image/png;base64," + PNG]) == [JPEG, PNG]
    assert support.pruefe_bilder(None) == []
    for bad, text in (([JPEG] * 5, "Höchstens"), (["%%%"], "beschädigt"),
                      ([base64.b64encode(b"GIF89a....").decode()], "JPG oder PNG"),
                      ("kein-liste", "ungültig")):
        with pytest.raises(ValueError, match=text):
            support.pruefe_bilder(bad)


def test_bild_und_aufwand_in_der_nachricht(kb):
    found = kb.search("Menü", 2000)
    msgs = support.build_messages("Was ist falsch?", [], found, support.DEFAULTS,
                                  "gruendlich", [JPEG])
    assert msgs[-1]["images"] == [JPEG]
    assert "BILD:" in msgs[0]["content"] and "GRÜNDLICH" in msgs[0]["content"]
    msgs = support.build_messages("x", [], found, support.DEFAULTS, "schnell")
    assert "images" not in msgs[-1] and "SCHNELL" in msgs[0]["content"]


def test_eigener_pc_unbegrenzt(site):
    url, _ = site
    info = json.loads(urllib.request.urlopen(url + "/api/info?pc=abcdefgh1").read())
    assert info["tokens"]["unbegrenzt"] is True
    assert set(info["stufen"]) == {"schnell", "normal", "gruendlich"}
    msgs = ask(url, "Hallo", pc="abcdefgh1")
    assert msgs[-2]["tokens"]["unbegrenzt"] and msgs[-2]["kosten"] > 0


def test_besucher_zahlt_tokens(site):
    url, _ = site
    msgs = ask(url, "Wie mache ich ein Menü?", headers=BESUCHER, pc="besucher-1", stufe="normal")
    preis = msgs[-2]["kosten"]
    assert preis == support.kosten("Wie mache ich ein Menü?", 100, "normal", 0, support.DEFAULTS)
    assert msgs[-2]["tokens"]["rest"] == 20000 - preis
    # Bild kostet extra und wird an Ollama weitergegeben
    msgs = ask(url, "", headers=BESUCHER, pc="besucher-1", stufe="schnell", bilder=[JPEG])
    sent = FakeOllama.seen[-1]
    assert sent["messages"][-1]["images"] == [JPEG]
    assert sent["options"]["num_predict"] == support.STUFEN["schnell"]["num_predict"]
    assert msgs[-2]["kosten"] == support.kosten(
        "Was siehst du auf dem Bild? Stimmt da etwas nicht?", 100, "schnell", 1, support.DEFAULTS)


def test_besucher_ohne_tokens_bekommt_hinweis(site):
    url, _ = site
    support.Handler.budget.charge("pc:besucher-2", "ip:203.0.113.7", 20000)
    n = len(FakeOllama.seen)
    msgs = ask(url, "Hallo", headers=BESUCHER, pc="besucher-2")
    assert "aufgebraucht" in msgs[-1]["fehler"] and "Uhr" in msgs[-1]["fehler"]
    assert msgs[0]["tokens"]["rest"] == 0
    assert len(FakeOllama.seen) == n                  # Ollama wurde nicht gefragt


def test_zu_wenig_tokens_fuer_bild(site):
    url, _ = site
    support.Handler.budget.charge("pc:besucher-3", "ip:203.0.113.7", 19900)
    msgs = ask(url, "Schau mal", headers=BESUCHER, pc="besucher-3", bilder=[JPEG])
    assert "Bild" in msgs[-1]["fehler"] and "ohne Bild" in msgs[-1]["fehler"]


def test_kaputtes_bild_wird_abgelehnt(site):
    url, _ = site
    with pytest.raises(urllib.error.HTTPError) as e:
        ask(url, "x", bilder=["%%%"])
    assert e.value.code == 400 and "beschädigt" in e.value.read().decode()


def test_lokal_begrenzt():
    ollama = start(FakeOllama)
    cfg = dict(support.DEFAULTS, port=0, lokal_begrenzt=True,
               ollama="http://127.0.0.1:{}".format(ollama.server_port))
    srv = support.make_server(cfg)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        url = "http://127.0.0.1:{}".format(srv.server_port)
        info = json.loads(urllib.request.urlopen(url + "/api/info?pc=abcdefgh9").read())
        assert info["tokens"]["unbegrenzt"] is False and info["tokens"]["rest"] == 20000
    finally:
        srv.shutdown()
        ollama.shutdown()


def test_modell_kann_keine_bilder():
    assert "keine Bilder" in support._ollama_fehler("model does not support images", True, "gemma3:1b")
    assert "Ollama meldet" in support._ollama_fehler("anderes", True, "x")


# ------------------------------------------------------------ KI-Antwort prüfen
FALSCH = ("So geht es:\n```python\nimport lcdlib\nlcdlib.init(sda=21, scl=22)\n",
          "lcdlib.blink(3)\nlcdlib.print(\"Hi\", farbe=2)\n```\n")


def test_falsche_ki_antwort_wird_gemeldet(site):
    url, _ = site
    FakeOllama.parts = FALSCH
    msgs = ask(url, "Wie lasse ich das Display blinken?")
    check = [m for m in msgs if "antwort_check" in m]
    assert check, msgs
    text = " ".join(check[0]["antwort_check"])
    assert "lcdlib.blink gibt es nicht" in text and "cursor_blink" in text
    assert "farbe" in text
    assert msgs[-1] == {"fertig": True}


def test_richtige_ki_antwort_ohne_warnung(site):
    url, _ = site
    FakeOllama.parts = ("```python\nimport lcdlib\nlcdlib.init(sda=21, scl=22)\n",
                        "lcdlib.print(\"Hallo\")\nmenu = lcdlib.Menu(\"Start\")\n"
                        "menu.add(\"Los\", value=1)\nwahl = menu.run()\n```")
    msgs = ask(url, "Wie zeige ich Text?")
    assert not [m for m in msgs if "antwort_check" in m]


def test_antwort_pruefen_text_ohne_code():
    assert support.antwort_pruefen("Nimm lcdlib.zeige_text() dafür.")[0].startswith("lcdlib.zeige_text")
    assert support.antwort_pruefen("Nimm lcdlib.print() dafür.") == []
    assert support.antwort_pruefen("") == []


def test_oled_meldungen_in_fehler_doku():
    text = open(os.path.join(ROOT, "docs", "FEHLER.md"), encoding="utf-8").read()
    assert "### OLED (OLED-FEHLER)" in text and "Kein OLED gefunden" in text


def test_oled_regeln_im_systemprompt():
    p = support.SYSTEM_PROMPT
    assert "KEINE Menüs" in p and "{{name}}" in p and "sda2" in p


def test_oled_fehler_wird_analysiert(kb):
    q = "OLED-FEHLER:\nKein OLED gefunden (erwartet 0x3C oder 0x3D).\nGefunden: 0x27"
    found = kb.search(q)
    assert any("Kein OLED gefunden" in c.text for c in found[:3]), titles(found[:3])


def schritte(msgs):
    return [m["schritt"] for m in msgs if "schritt" in m]


def test_schritte_zeigen_was_die_ki_macht(site):
    url, _ = site
    code = ("import lcdlib\nlcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)\n"
            "lcdlib.mesage('Hallo', seconds=2)\n")
    msgs = ask(url, "Was ist hier falsch?\n" + code)
    st = schritte(msgs)
    assert any("Ich prüfe deinen Code (3 Zeilen)" in s for s in st), st
    assert any(s.startswith("Code geprüft: 1 Fehler") for s in st), st
    assert any("in der Doku nachgeschaut" in s for s in st), st
    assert st[-1] == "Ich schreibe die Antwort …"
    # alle Schritte kommen vor dem ersten Antworttext
    first_text = next(i for i, m in enumerate(msgs) if "text" in m)
    assert all(i < first_text for i, m in enumerate(msgs) if "schritt" in m)


def test_schritt_bei_fehlermeldung(site):
    url, _ = site
    st = schritte(ask(url, "NameError: name 'Ziet' isn't defined"))
    assert any("Fehlermeldung" in s and "NameError" in s for s in st), st
    assert not any("prüfe deinen Code" in s for s in st)


def test_gruss_ohne_quellen(site):
    url, _ = site
    msgs = ask(url, "hi")
    assert next(m for m in msgs if "quellen" in m)["quellen"] == []
    assert schritte(msgs) == ["Ich schreibe die Antwort …"]


@pytest.mark.parametrize("frage, erwartet", [
    ("hi wiie konfiguriere ich einen lautsprechr also welchen code brauche ichh", "sound"),
    ("welchen code brauche ich für einen buzzer", "sound"),
    ("tastr abfragen", "Taster"),
    ("lauftxet über zwei oleds", "scroll_text"),
    ("smiley auf dem display", "emoji"),
])
def test_tippfehler_und_andere_woerter(kb, frage, erwartet):
    found = kb.search(frage, 3500)
    assert any(erwartet in c.text for c in found[:2]), titles(found[:3])


def test_zitat_aus_der_frage_ist_kein_ki_fehler():
    frage = "Was ist falsch?\nimport lcdlib\nlcdlib.mesage('Hallo', seconds=2)"
    antwort = ("Bei `lcdlib.mesage` fehlt ein s. Falsch:\n```python\n"
               "lcdlib.mesage('Hallo', seconds=2)\n```\nRichtig:\n```python\n"
               "lcdlib.message('Hallo', seconds=2)\n```")
    assert support.antwort_pruefen(antwort, frage=frage) == []
    # erfindet die KI selbst etwas, wird es weiter gemeldet
    falsch = antwort + "\n```python\nlcdlib.blinke(3)\n```"
    assert any("blinke" in t for t in support.antwort_pruefen(falsch, frage=frage))


@pytest.mark.parametrize("text, ja", [
    ("die antwortmachtkein sinn", True), ("das stimmt nicht", True),
    ("macht keinen Sinn", True), ("das ist falsch, nochmal bitte", True),
    ("Danke!", False), ("ist das sinnvoll so", False), ("wie mache ich ein menü", False),
    ("das stimmt nicht\nimport lcdlib\nlcdlib.init()", False),
])
def test_beschwerde_erkennen(text, ja):
    assert support.ist_beschwerde(text) == ja


def test_beschwerde_beantwortet_die_frage_davor_neu(site):
    """Genau der Verlauf aus dem Bild: falsche Antwort, dann „macht kein Sinn“."""
    url, _ = site
    verlauf = [{"role": "user", "content": "wiie konfiguriere ich einen lautsprechr also "
                                           "welchen code brauche ichh"},
               {"role": "assistant", "content": "Bei OSError ENODEV fehlt der Kontakt."}]
    msgs = ask(url, "die antwortmachtkein sinn", verlauf)
    st = schritte(msgs)
    assert st[0].startswith("Okay, ich beantworte deine Frage davor nochmal"), st
    sent = FakeOllama.seen[-1]["messages"]
    system = sent[0]["content"]
    # die Doku zum Lautsprecher ist dabei, die falsche Antwort nicht mehr
    assert "from lcdlib import tone" in system and "Behaupte NIE" in system
    assert not any("ENODEV" in m["content"] for m in sent[1:])
    assert "lautsprechr" in sent[-1]["content"]


def test_wissen_lautsprecher_code(kb):
    found = kb.search("wiie konfiguriere ich einen lautsprechr also welchen code brauche ichh", 3500)
    assert any("Lautsprecher / Buzzer" in c.title for c in found[:2]), titles(found[:3])


# ---------------------------------------------------------------------------
# Tippfehler in Befehlen sicher erkennen (ohne KI)
# ---------------------------------------------------------------------------

def tipps(frage):
    befunde, _, fehlen = support.pruefung(frage)
    return [(t["falsch"], t["richtig"]) for t in support.tippfehler(frage, fehlen, befunde)]


@pytest.mark.parametrize("frage, falsch, richtig", [
    ('lcdlib.print_cenntral(1, "Hallo")', "lcdlib.print_cenntral", "lcdlib.print_center"),
    ('warum geht lcdlib.mesage("hi") nicht', "lcdlib.mesage", "lcdlib.message"),
    ('oled.animtion("weinen")', "oled.animtion", "oled.animation"),
    ("piezo.pieps(4)", "piezo.pieps", "piezo.piep"),
    ('sound.plai("C D E")', "sound.plai", "sound.play"),
    ("warum geht print_cenntral nicht", "print_cenntral", "lcdlib.print_center"),
    ('import lcdlib\nm = lcdlib.Menu("Start")\nm.ad("Spiel", print)', "m.ad", "m.add"),
    ("lcdlib.menu()", "lcdlib.menu", "lcdlib.Menu"),
])
def test_tippfehler_im_befehl_erkannt(frage, falsch, richtig):
    assert (falsch, richtig) in tipps(frage)


def test_tippfehler_gibt_richtige_zeile():
    t = support.tippfehler('x = 1\nlcdlib.print_cenntral(1, "Hallo (du)")\n',
                           support.pruefung('lcdlib.print_cenntral(1, "Hallo (du)")')[2])[0]
    assert t["zeile_alt"] == 'lcdlib.print_cenntral(1, "Hallo (du)")'
    assert t["zeile_neu"] == 'lcdlib.print_center(1, "Hallo (du)")'
    assert "print_center" in t["befehl"]


@pytest.mark.parametrize("frage", [
    "hi",
    "Wie mache ich ein Menü ohne Zurück?",
    "Mein Lautsprecher piept zu spät, was kann ich machen?",
    "def mein_test():\n    zaehler_neu = 3\n    mein_test()\n",
    "import lcdlib\nlcdlib.print_center(1, 'Hallo')\nlcdlib.message('x', seconds=2)",
    "from lcdlib import piezo\npiezo.piep(4)\npiezo.an(4, 2000)",
    "print('hallo')\nlen([1, 2])\nrange(3)",
    "oled.text_mitte('hi')",                     # Vorschlag nicht sicher genug
    "import lcdlib\nb = lcdlib.Button(4)",       # Klasse/Funktion: nicht sicher
    "x.print_cenntral()",                        # gehört zu fremdem Objekt
    "zeit_ms = time.ticks_ms()\nprint(reax_zeit)",
    "lcdlib.print_center(1, spieler_name)",
])
def test_keine_falschen_tippfehler(frage):
    assert tipps(frage) == []


def test_tippfehler_text_fuer_die_ki():
    _, _, fehlen = support.pruefung("lcdlib.mesage('hi')")
    text = support.tippfehler_text(support.tippfehler("lcdlib.mesage('hi')", fehlen))
    assert "lcdlib.mesage" in text and "lcdlib.message" in text


def test_tippfehler_im_support(site):
    url, _ = site
    msgs = ask(url, 'Warum geht das nicht?\nimport lcdlib\nlcdlib.print_cenntral(1, "Hallo")')
    tipp = next(m for m in msgs if "tippfehler" in m)["tippfehler"]
    assert tipp[0]["richtig"] == "lcdlib.print_center"
    assert any("Tippfehler" in s and "print_center" in s for s in schritte(msgs))
    system = FakeOllama.seen[0]["messages"][0]["content"]
    assert "lcdlib.print_center" in system and "print_cenntral" in system
    # die Doku zum richtigen Befehl wird mitgeschickt
    assert "print_center(" in system


def test_tippfehler_kasten_auf_der_webseite():
    html = open(os.path.join(os.path.dirname(support.__file__), "index.html"), encoding="utf-8").read()
    assert "m.tippfehler" in html and "function tippBox" in html



# ---------------------------------------------------------------------------
# Selbstkorrektur, Nachdenken (Gründlich), Text auf Bildern abschreiben
# ---------------------------------------------------------------------------
RICHTIG = ("```python\nimport lcdlib\nlcdlib.init(sda=21, scl=22)\nlcdlib.cursor_blink(True)\n```",)


def test_selbstkorrektur_bei_erfundenem_befehl(site):
    url, _ = site
    FakeOllama.queue = [FALSCH, RICHTIG]
    msgs = ask(url, "Wie lasse ich das Display blinken?")
    korr = next(m for m in msgs if "korrektur" in m)["korrektur"]
    assert any("lcdlib.blink" in k for k in korr)
    assert {"korrigiert": True} in msgs
    assert not [m for m in msgs if "antwort_check" in m]       # zweite Fassung ist richtig
    zweite = FakeOllama.seen[-1]["messages"]
    assert zweite[-2]["role"] == "assistant" and "lcdlib.blink" in zweite[-2]["content"]
    assert "AUTOMATISCHE PRÜFUNG DEINER ANTWORT" in zweite[-1]["content"]
    # Text nach der Korrektur ist die neue Antwort
    i = next(k for k, m in enumerate(msgs) if "korrektur" in m)
    assert "".join(m.get("text", "") for m in msgs[i:]) == RICHTIG[0]
    assert msgs[-1] == {"fertig": True}
    # beide Durchgänge werden abgerechnet
    assert next(m for m in msgs if "kosten" in m)["kosten"] > support.kosten(
        "Wie lasse ich das Display blinken?", 100, "normal", 0, support.DEFAULTS)


def test_keine_korrektur_bei_richtiger_antwort(site):
    url, _ = site
    FakeOllama.parts = RICHTIG
    msgs = ask(url, "Wie lasse ich den Cursor blinken?")
    assert not [m for m in msgs if "korrektur" in m]
    assert len(FakeOllama.seen) == 1


def test_selbstkorrektur_kann_man_ausschalten():
    ollama = start(FakeOllama)
    cfg = dict(support.DEFAULTS, port=0, selbstkorrektur=False,
               ollama="http://127.0.0.1:{}".format(ollama.server_port))
    srv = support.make_server(cfg)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        FakeOllama.seen, FakeOllama.queue, FakeOllama.parts = [], [], FALSCH
        msgs = ask("http://127.0.0.1:{}".format(srv.server_port), "blinken?")
        assert [m for m in msgs if "antwort_check" in m] and len(FakeOllama.seen) == 1
    finally:
        srv.shutdown()
        ollama.shutdown()
        FakeOllama.parts = ("Nimm ", "`Zurück=False`", ".")


@pytest.mark.parametrize("text, antwort", [
    ("Hallo", "Hallo"),
    ("<denken>\n- Frage: Menü\n</denken>\nNimm `Zurück=False`.", "Nimm `Zurück=False`."),
    ("  <denken>nur gedacht, Ende vergessen", "nur gedacht, Ende vergessen"),
    ("Text mit <denken> mitten drin", "Text mit <denken> mitten drin"),
])
def test_ohne_denken(text, antwort):
    assert support.ohne_denken(text) == antwort


def test_gruendlich_denkt_zuerst_nach(site, kb):
    found = kb.search("Menü", 2000)
    system = support.build_messages("x", [], found, support.DEFAULTS, "gruendlich")[0]["content"]
    assert "<denken>" in system and "</denken>" in system
    for stufe in ("schnell", "normal"):
        assert "<denken>" not in support.build_messages("x", [], found, support.DEFAULTS, stufe)[0]["content"]
    url, _ = site
    FakeOllama.parts = ("<denken>\n- Gefragt: lcdlib.blink?\n</denken>\n",) + RICHTIG
    msgs = ask(url, "Wie blinkt der Cursor?", stufe="gruendlich")
    assert any("denke erst nach" in s for s in schritte(msgs))
    # erfundener Befehl NUR im Nachdenken zählt nicht als Fehler der Antwort
    assert not [m for m in msgs if "korrektur" in m or "antwort_check" in m]


def test_bild_text_wird_abgeschrieben_und_geprueft(site):
    url, _ = site
    FakeOllama.queue = [("```\nTraceback (most recent call last):\n  File \"<stdin>\", line 4\n"
                         "NameError: name 'zeit' isn't defined\n```",), ("Antwort",)]
    msgs = ask(url, "", bilder=[JPEG], stufe="normal")
    erste, zweite = FakeOllama.seen[0], FakeOllama.seen[1]
    assert erste["messages"][-1]["images"] == [JPEG]
    assert erste["messages"][-1]["content"] == support.BILD_ABSCHREIBEN
    assert erste["options"]["num_predict"] == 700
    system = zweite["messages"][0]["content"]
    assert "TEXT AUF DEM BILD" in system and "NameError" in system
    assert "AUTOMATISCHE FEHLERANALYSE" in system            # sicher erkannt
    s = schritte(msgs)
    assert any("Auf dem Bild steht Text" in x for x in s) and any("NameError" in x for x in s)
    assert "".join(m.get("text", "") for m in msgs) == "Antwort"


def test_bild_mit_tippfehler_im_code(site):
    url, _ = site
    FakeOllama.queue = [("import lcdlib\nlcdlib.init()\nlcdlib.mesage('Hi', seconds=2)",), ("ok",)]
    msgs = ask(url, "warum geht das nicht?", bilder=[JPEG])
    tipp = next(m for m in msgs if "tippfehler" in m)["tippfehler"]
    assert tipp[0]["richtig"] == "lcdlib.message"
    assert "lcdlib.message('Hi', seconds=2)" == tipp[0]["zeile_neu"]


def test_bild_ohne_text(site):
    url, _ = site
    FakeOllama.queue = [("KEIN TEXT",), ("Ich sehe ein Steckbrett.",)]
    msgs = ask(url, "Ist das richtig verkabelt?", bilder=[JPEG])
    system = FakeOllama.seen[1]["messages"][0]["content"]
    assert "TEXT AUF DEM BILD" not in system and "SDA→GPIO 21" in system
    assert not any("Auf dem Bild steht Text" in x for x in schritte(msgs))


def test_schnell_schreibt_bild_nicht_ab(site):
    url, _ = site
    ask(url, "Was siehst du?", bilder=[JPEG], stufe="schnell")
    assert len(FakeOllama.seen) == 1


def test_webseite_kann_denken_und_korrektur():
    html = open(os.path.join(os.path.dirname(support.__file__), "index.html"), encoding="utf-8").read()
    for teil in ("function teileDenken", "m.korrektur", "m.korrigiert", "m.korrektur_abbruch",
                 "details class=\\\"denken\\\"".replace("\\\\", "\\")):
        assert teil.replace('\\"', '"') in html or teil in html, teil


# ---------------------------------------------------------------------------
# Kaputte Anfragen dürfen den Server nie zum Absturz bringen
# ---------------------------------------------------------------------------
def roh(url, path, data):
    req = urllib.request.Request(url + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


@pytest.mark.parametrize("stufe", [[], {}, ["gruendlich"], {"a": 1}, 5, None, "quatsch"])
def test_stufe_mit_falschem_typ(site, stufe):
    url, _ = site
    msgs = ask(url, "Wie mache ich ein Menü?", stufe=stufe)
    assert msgs[-1] == {"fertig": True}


def test_kaputte_unicode_zeichen(site):
    url, _ = site
    st, txt = roh(url, "/api/frage", b'{"frage": "lcdlib.mesage(\\ud800)"}')
    assert st == 200 and '"fertig"' in txt
    st, txt = roh(url, "/api/pruefen", b'{"code": "lcdlib.mesage(\\ud800)"}')
    assert st == 200 and json.loads(txt)["tippfehler"][0]["richtig"] == "lcdlib.message"


def test_zu_tief_verschachtelt(site):
    url, _ = site
    tief = b"[" * 100000 + b"]" * 100000
    for path in ("/api/frage", "/api/pruefen"):
        st, _ = roh(url, path, tief)
        assert st == 400


@pytest.mark.parametrize("feld, wert", [
    ("verlauf", [{"role": "user", "content": 5}, None, [], "x", {"role": "system", "content": "x"}]),
    ("verlauf", {"a": 1}), ("pc", 5), ("pc", ["x"]), ("bilder", {"a": 1}), ("bilder", [5]),
    ("frage", ["Menü"]), ("frage", 12), ("frage", {"x": 1}),
])
def test_felder_mit_falschem_typ(site, feld, wert):
    url, _ = site
    st, txt = roh(url, "/api/frage", json.dumps({"frage": "Menü?", feld: wert}).encode())
    assert st in (200, 400)
    if st == 200:
        assert '"fertig"' in txt or '"fehler"' in txt
