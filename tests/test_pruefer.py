"""Tests für support/pruefer.py: Befehlswissen und Code-Prüfung."""
import ast
import glob
import json
import os
import re
import subprocess
import sys
import threading
import urllib.request

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "support"))

import pruefer  # noqa: E402

KOPF = """from machine import Pin
from time import sleep
import lcdlib
lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
"""


def befunde(code, art=None):
    out = pruefer.pruefe(code)
    return [b for b in out if art is None or b["art"] == art]


def texte(code, art=None):
    return " | ".join(b["text"] for b in befunde(code, art))


# ------------------------------------------------------------ Befehlswissen
def test_alle_befehle_von_lcdlib_bekannt():
    import lcdlib
    lib = pruefer.library()
    public = [n for n in dir(lcdlib) if not n.startswith("_") and callable(getattr(lcdlib, n))
              and getattr(getattr(lcdlib, n), "__module__", "").startswith("lcdlib")]
    fehlt = [n for n in public if n not in lib.lcdlib.members and n not in pruefer.INTERN]
    assert not fehlt, fehlt
    assert len([e for e in lib.all_entries() if e.kind in ("func", "class", "inst")]) > 300


@pytest.mark.parametrize("name, teil", [
    ("message", "message(text, seconds=2.0, title=None)"),
    ("lcdlib.init", "address=0x27"),
    ("menu.add", "value=None"),
    ("sound.play", "melody, tempo=120"),
    ("rtc.seth", "seth(hour)"),
    ("sd.write", "write(name, data)"),
    ("transfer.send", "send(ip=None"),
    ("buttons", "up=None, down=None"),
    ("credits", "speed=0.7"),
    ("Keyboard", "max_length=None"),
])
def test_befehl_nachschlagen(name, teil):
    e = pruefer.library().lookup(name)
    assert e is not None and teil in pruefer.beschreibe(e)


def test_fast_alle_befehle_haben_beschreibung():
    lib = pruefer.library()
    top = [e for e in lib.lcdlib.members.values() if e.kind in ("func", "class", "inst")]
    ohne = [e.name for e in top if not e.doc]
    assert len(ohne) <= 2, ohne


def test_menu_einstellungen_und_init_einstellungen():
    lib = pruefer.library()
    assert "Zurück" in lib.lookup("Menu").sig.extra_kw
    assert "i2c_retries" in lib.lookup("init").sig.extra_kw


def test_befehle_in_frage():
    found, missing = pruefer.befehle_in("Wie geht lcdlib.credits und gibt es lcdlib.blink?")
    assert [e.name for e in found] == ["lcdlib.credits"]
    assert missing == [("lcdlib.blink", ["cursor_blink"])]
    found, _ = pruefer.befehle_in("wie mache ich einen ladebalken mit progress")
    assert "lcdlib.progress" in [e.name for e in found]


def test_erster_satz_mit_abkuerzung():
    assert pruefer.first_sentence("Stunde, z. B. rtc.seth(14). Rest.") == "Stunde, z. B. rtc.seth(14)"


# ------------------------------------------------------------ Prüfungen
@pytest.mark.parametrize("code, erwartet", [
    ("lcdlib.mesage('x')", "lcdlib.mesage gibt es nicht. Meintest du: message"),
    ("lcdlib.message('x', secnds=2)", "„secnds“ gibt es nicht. Meintest du: seconds"),
    ("lcdlib.print_center('Hallo')", "braucht noch: text"),
    ("lcdlib.print_center(1, 'a', 'b', 'c')", "nimmt höchstens 2 Werte"),
    ("lcdlib.init(adress=0x27)", "Meintest du: address"),
    ("lcdlib.Menu('X', Zurueck=False)", "Meintest du: ZURÜCK, Zurück, zurück"),
    ("from lcdlib import sound\nsound.paly([])", "sound.paly gibt es nicht. Meintest du: play"),
    ("from lcdlib import crdits", "„crdits“ gibt es in lcdlib nicht. Meintest du: credits"),
    ("def f():\n    m = lcdlib.Menu('x')\n    m.ad('y')\n    m.run()", "m.ad gibt es nicht"),
])
def test_lcdlib_aufrufe(code, erwartet):
    assert erwartet in texte(KOPF + code, "fehler")


def test_eigene_funktion_zu_wenig_werte():
    code = KOPF + "def warten(Zeit):\n    sleep(Zeit)\n\ndef f():\n    warten()\n"
    t = texte(code, "fehler")
    assert "warten() braucht 1 Wert(e) (Zeit), bekommt 0" in t


def test_menuefunktion_mit_klammern_oder_parametern():
    code = KOPF + ("def A():\n    pass\n\ndef B(x):\n    pass\n\n"
                   "def H():\n    menu = lcdlib.Menu('H')\n    menu.add('a', A())\n"
                   "    menu.add('b', B)\n    menu.run()\n\nlcdlib.run(H(), globals())\n")
    t = texte(code, "fehler")
    assert "die Klammern weglassen: menu.add('a', A)" in t
    assert "B braucht 1 Wert(e), aber ein Menü ruft Funktionen ohne Werte auf" in t
    assert "lcdlib.run(H, globals())" in t


def test_menuefunktion_aus_fabrik_ist_richtig():
    # abspielen(name) gibt eine Funktion zurück -> menu.add(name, abspielen(name)) ist ok
    code = KOPF + ("def abspielen(name):\n    def spielen():\n        print(name)\n"
                   "    return spielen\n\ndef mit_lambda(n):\n    return lambda: print(n)\n\n"
                   "menu = lcdlib.Menu('M')\nmenu.add('a', abspielen('a'))\n"
                   "menu.add('b', mit_lambda('b'))\nmenu.run()\n")
    assert not [t for t in texte(code, "fehler") if "Klammern" in t]


def test_menue_kreis_wie_im_reaktionstest():
    code = KOPF + '''
def Training():
    menu = lcdlib.Menu("Bereit?", Zurück=False)
    menu.add("Starten", Reax_Test)
    menu.add("Hauptmenü", Hauptmenü)
    menu.run()
    if lcdlib.confirm("Wiederholen?"):
        Training()

def Reax_Test():
    pass

def Trainieren():
    Training()

def Hauptmenü():
    menu = lcdlib.Menu("HAUPTMENÜ")
    menu.add("Trainieren", Trainieren)
    menu.run()

lcdlib.run(Hauptmenü, globals())
'''
    w = befunde(code, "warnung")
    kreis = [b for b in w if b["text"].startswith("Kreis:")]
    assert kreis and kreis[0]["funktion"] == "Training"
    assert "Hauptmenü → Trainieren → Training → Hauptmenü" in kreis[0]["text"]
    assert 'menu.add("Hauptmenü", Hauptmenü)' in kreis[0]["text"]
    selbst = [b for b in w if "ruft sich selbst auf" in b["text"]]
    assert selbst and selbst[0]["code"] == "Training()"


def test_menue_oeffnet_sich_selbst():
    code = KOPF + ("def P():\n    menu = lcdlib.Menu('P')\n    menu.add('x', P)\n    menu.run()\n")
    assert "P ruft sich selbst auf" in texte(code, "warnung")


def test_global_fehlt_und_nur_lokal():
    code = KOPF + ("Punkte = 0\nSignal = 1\n\ndef Spiel():\n    Punkte = Punkte + 1\n\n"
                   "def Wahl():\n    Signal = 2\n\ndef Zeige():\n    print(Signal, Punkte)\n")
    assert "global Punkte fehlt → UnboundLocalError" in texte(code, "fehler")
    assert "Wahl setzt „Signal“ nur für sich selbst" in texte(code, "hinweis")
    code2 = KOPF + "x = 0\n\ndef f():\n    x += 1\n"
    assert "global x fehlt" in texte(code2, "fehler")


def test_global_richtig_ist_kein_fehler():
    code = KOPF + "Punkte = 0\n\ndef Spiel():\n    global Punkte\n    Punkte = Punkte + 1\n"
    assert not befunde(code, "fehler")


def test_name_fehlt_mit_import_tipp():
    code = KOPF.replace("from time import sleep\n", "") + "def f():\n    sleep(1)\n" + "\n" * 8
    assert "„sleep“ ist nirgends festgelegt → NameError. Oben ins Programm: from time import sleep" \
        in texte(code, "fehler")


def test_tippfehler_bei_variable():
    code = KOPF + "Zeit = 5\n\ndef f():\n    print(Ziet)\n" + "\n" * 6
    assert "Meintest du: Zeit" in texte(code, "fehler")


def test_global_tippfehler():
    code = KOPF + "reaktionszeit = 0\n\ndef f():\n    global reaktinnszeit\n    print(reaktionszeit)\n"
    assert "Meintest du: reaktionszeit" in texte(code, "hinweis")


def test_value_ohne_klammern():
    code = KOPF + "RK = Pin(14, Pin.IN, Pin.PULL_UP)\n\ndef f():\n    if RK.value == 0:\n        pass\n"
    assert "RK.value ohne Klammern" in texte(code, "fehler")


def test_pins():
    code = KOPF + "LED = Pin(35, Pin.OUT)\nX = Pin(7, Pin.IN)\nOK = Pin(27, Pin.IN)\n"
    t = texte(code)
    assert "GPIO 35 kann nur lesen" in t and "GPIO 7 gehört zum Flash" in t
    assert "Pin 27 wird mehrfach benutzt: OK und Taste ok" in t


def test_menu_run_wert_verworfen():
    code = KOPF + "def f():\n    menu = lcdlib.Menu('S')\n    menu.add('a', value=1)\n    menu.run()\n"
    assert "wahl = menu.run()" in texte(code, "warnung")
    ok = KOPF + "def f():\n    menu = lcdlib.Menu('S')\n    menu.add('a', value=1)\n    w = menu.run()\n"
    assert not befunde(ok, "warnung")


def test_syntaxfehler():
    code = KOPF + "def f():\n    x = 1\nbreak\n"
    t = texte(code, "fehler")
    assert "'break' outside loop" in t


def test_tipp_lcdlib_run():
    code = KOPF + "def An():\n    pass\n\nAn()\n"
    assert "lcdlib.run(An, globals())" in texte(code, "tipp")


# ------------------------------------------------------------ Code in Fragen
def test_code_aus_frage_mit_text_und_traceback():
    frage = ("warum geht das nicht\ndef Spiel():\n    Punkte = Punkte + 1\n    lcdlib.mesage('x')\n"
             "Spiel()\nTraceback (most recent call last):\n  File \"<stdin>\", line 5\n"
             "UnboundLocalError: local variable referenced before assignment")
    t = " | ".join(b["text"] for b in pruefer.pruefe_text(frage))
    assert "global Punkte fehlt" in t and "Meintest du: message" in t
    assert "nirgends festgelegt" not in t       # Ausschnitt: lcdlib nicht bemängeln
    assert "TIPP" not in t


def test_codeblock_in_frage():
    frage = "Mein Code:\n```python\nimport lcdlib\nlcdlib.init(adress=0x27)\n```\nwas ist falsch?"
    assert "address" in pruefer.pruefe_text(frage)[0]["text"]


@pytest.mark.parametrize("frage", [
    "Wie mache ich ein Menü ohne Zurück?",
    "lcdlib.message(\"Hallo\") zeigt nichts an\nund lcdlib.clear() auch nicht, warum?",
    "Mein LCD zeigt nur Kästchen. Was tun?",
])
def test_normale_fragen_ohne_befunde(frage):
    assert pruefer.pruefe_text(frage) == []


# ------------------------------------------------------------ keine Fehlalarme
def test_beispiele_ohne_fehlalarm():
    for path in glob.glob(os.path.join(ROOT, "examples", "**", "*.py"), recursive=True):
        code = open(path, encoding="utf-8").read()
        schlimm = [b for b in pruefer.pruefe(code) if b["art"] in ("fehler", "warnung")]
        assert not schlimm, (path, schlimm)


def test_doku_codebloecke_ohne_fehler():
    n = 0
    for path in glob.glob(os.path.join(ROOT, "docs", "*.md")) + [
            os.path.join(ROOT, "README.md"), os.path.join(ROOT, "support", "wissen.md")]:
        for block in re.findall(r"```python\n(.*?)```", open(path, encoding="utf-8").read(), re.S):
            try:
                ast.parse(block)
            except SyntaxError:
                continue
            n += 1
            schlimm = [b for b in pruefer.pruefe(block) if b["art"] == "fehler"]
            assert not schlimm, (path, block, schlimm)
    assert n > 80


def test_kommandozeile(tmp_path):
    f = tmp_path / "p.py"
    f.write_text(KOPF + "lcdlib.mesage('x')\n", encoding="utf-8")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "support", "pruefer.py"), str(f)],
                       capture_output=True, text=True, encoding="utf-8")
    assert "FEHLER" in r.stdout and "Meintest du: message" in r.stdout


def test_api_doku_aktuell():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "api_doku.py"), "--check"],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout


# ------------------------------------------------------------ im Support
import server as support  # noqa: E402
from test_support import FakeOllama, start  # noqa: E402


def test_systemprompt_mit_pruefung_und_befehlen():
    kb = support.Knowledge()
    frage = KOPF + "def f():\n    lcdlib.mesage('x', secnds=2)\n\ngibt es lcdlib.blink? und lcdlib.credits?"
    msgs = support.build_messages(frage, [], kb.search(frage, 3000), support.DEFAULTS)
    sysmsg = msgs[0]["content"]
    assert "AUTOMATISCHE CODE-PRÜFUNG" in sysmsg and "lcdlib.mesage gibt es nicht" in sysmsg
    assert "BEFEHLE AUS DER FRAGE" in sysmsg and "lcdlib.credits(lines, speed=0.7" in sysmsg
    assert "GIBT ES NICHT" in sysmsg and "lcdlib.blink – ähnlich: cursor_blink" in sysmsg
    assert sysmsg.index("CODE-PRÜFUNG") < sysmsg.index("DOKU-AUSZÜGE:\n")


@pytest.fixture
def site():
    ollama = start(FakeOllama)
    cfg = dict(support.DEFAULTS, port=0, ollama="http://127.0.0.1:{}".format(ollama.server_port))
    srv = support.make_server(cfg)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    FakeOllama.seen = []
    FakeOllama.model_ok = True
    yield "http://127.0.0.1:{}".format(srv.server_port)
    srv.shutdown()
    ollama.shutdown()


def post(url, path, data):
    req = urllib.request.Request(url + path, data=json.dumps(data).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode()


def test_nur_pruefen_ohne_ki(site):
    res = json.loads(post(site, "/api/pruefen", {"code": KOPF + "lcdlib.mesage('x')\n"}))
    assert res["code_gefunden"] and "Meintest du: message" in res["befunde"][0]["text"]
    assert FakeOllama.seen == []                    # keine KI gefragt
    assert res["tippfehler"][0]["richtig"] == "lcdlib.message"
    assert res["tippfehler"][0]["zeile_neu"] == "lcdlib.message('x')"
    res = json.loads(post(site, "/api/pruefen", {"code": "gibt es lcdlib.blink?"}))
    assert res["fehlen"] == [{"name": "lcdlib.blink", "aehnlich": ["cursor_blink"]}]


def test_frage_liefert_pruefung_vor_der_antwort(site):
    body = post(site, "/api/frage", {"frage": KOPF + "lcdlib.mesage('x')\nwarum?"})
    msgs = [json.loads(l) for l in body.splitlines() if l.strip()]
    i = next(k for k, m in enumerate(msgs) if "pruefung" in m)
    j = next(k for k, m in enumerate(msgs) if "text" in m)
    assert i < j and msgs[i]["pruefung"][0]["art"] == "fehler"


# ------------------------------------------------------------ lange Programme kürzen
def _langes_programm():
    teile = [KOPF, "Zahl = 0\n"]
    for i in range(40):
        teile.append("def Fuell{}():\n".format(i) + "".join(
            "    lcdlib.print_line(0, 'Zeile {} von Funktion {}')\n".format(k, i) for k in range(8)))
    teile.append("def Training():\n    menu = lcdlib.Menu('T')\n    menu.add('H', Hauptmenü)\n    menu.run()\n\n")
    teile.append("def Hauptmenü():\n    menu = lcdlib.Menu('H')\n    menu.add('T', Training)\n    menu.run()\n\n")
    teile.append("def Rechnen():\n    return 10 // Zahl\n\n")
    teile.append("lcdlib.run(Hauptmenü, globals())\n")
    return "".join(teile)


def test_kurzes_programm_bleibt_ganz():
    frage = KOPF + "def f():\n    pass\nwarum?"
    assert pruefer.frage_fuer_ki(frage, [], 8000) == frage


def test_langes_programm_wird_klug_gekuerzt():
    code = _langes_programm()
    assert len(code) > 15000
    frage = code + "\nwarum springt das Menü zwischen Hauptmenü und Training?"
    b = pruefer.pruefe_text(frage)
    k = pruefer.frage_fuer_ki(frage, b, 5000)
    assert len(k) < 8000
    assert "menu.add('H', Hauptmenü)" in k and "menu.add('T', Training)" in k   # ganz
    assert "def Fuell3(): …   # Zeile" in k                                       # gekürzt
    assert k.rstrip().endswith("Training?")                                       # Frage bleibt


def test_funktion_aus_traceback_immer_ganz():
    code = _langes_programm()
    frage = code + ('\nTraceback (most recent call last):\n  File "<stdin>", line 9, in Rechnen\n'
                    'ZeroDivisionError: divide by zero')
    k = pruefer.frage_fuer_ki(frage, pruefer.pruefe_text(frage), 3000)
    assert "return 10 // Zahl" in k and "ZeroDivisionError" in k


def test_server_nimmt_lange_programme(monkeypatch):
    kb = support.Knowledge()
    frage = _langes_programm() + "\nwarum springt das Menü?"
    # ganze Frage (nicht nur die ersten 4000 Zeichen) wird geprüft
    befunde, _, _ = support.pruefung(frage)
    assert any(b["text"].startswith("Kreis:") for b in befunde)


# ------------------------------------------------------------ Menü ohne Ausgang
KEIN_AUSGANG = """
import lcdlib
lcdlib.init(sda=21, scl=22)

def Test():
    lcdlib.print("Test")

def Training():
    menu = lcdlib.Menu("Bereit?", Zurück=False)
    menu.add("Ja", Test)
    menu.run()
    lcdlib.print("fertig")

lcdlib.run(Training)
"""


def _menu_warnung(code):
    return [b for b in pruefer.pruefe(code) if "kommt man nicht heraus" in b["text"]]


def test_menu_ohne_ausgang():
    w = _menu_warnung(KEIN_AUSGANG)
    assert len(w) == 1 and w[0]["funktion"] == "Training" and "Test" in w[0]["text"]
    assert w[0]["zeile"] == 11


@pytest.mark.parametrize("aenderung", [
    ('menu.add("Ja", Test)', 'menu.add("Ja", value=1)'),
    ('Zurück=False', 'Zurück=True'),
    ('lcdlib.print("Test")', 'lcdlib.print("Test")\n    return lcdlib.EXIT'),
    ('menu.add("Ja", Test)', 'menu.add("Ja", Test)\n    menu.add("Nein")'),
])
def test_menu_mit_ausgang_keine_warnung(aenderung):
    assert _menu_warnung(KEIN_AUSGANG.replace(*aenderung)) == []


# ------------------------------------------------------------ "{name}".format(...)
def test_format_mit_emoji_namen():
    code = ("from lcdlib import oled\nzeit = 5\n"
            "oled.scroll_text(\"Bestzeit {pokal} {} ms\".format(zeit))\n")
    b = [x for x in pruefer.pruefe(code) if "KeyError" in x["text"]]
    assert len(b) == 1 and b[0]["zeile"] == 3 and "{{pokal}}" in b[0]["text"]


@pytest.mark.parametrize("zeile, fehler", [
    ('"Zeit {zeit} ms".format(zeit)', True),
    ('"Zeit {zeit} ms".format(zeit=zeit)', False),
    ('"{{herz}} {} ms".format(5)', False),
    ('"{0} {1:>3}".format(1, 2)', False),
    ('"{name.x}".format(**werte)', False),
    ('"{a[0]}".format(a=[1])', False),
])
def test_format_namen(zeile, fehler):
    b = [x for x in pruefer.pruefe("werte = {}\nprint(" + zeile + ")\n") if "KeyError" in x["text"]]
    assert bool(b) == fehler, b


def test_oled_befehle_bekannt():
    lib = pruefer.library()
    for name in ("oled.print", "oled.emoji", "oled.scroll_text", "oled.print_line", "oled.init"):
        assert lib.lookup(name) is not None, name
    code = "from lcdlib import oled\noled.emoji('herz', grosse=32)\noled.blink()\n"
    texte = " ".join(b["text"] for b in pruefer.pruefe(code))
    assert "grosse" in texte and "oled.blink gibt es nicht" in texte


OLED_KOPF = "from lcdlib import oled\n"


@pytest.mark.parametrize("zeile, art, stueck", [
    ('oled.emoji("glücklch")', "fehler", "Meintest du: glücklich"),
    ('oled.emoji("hertz", size=32)', "fehler", "herz"),
    ('oled.emoji("gluecklich", display=3)', "fehler", "display=3"),
    ('oled.print("Hallo {hertz}")', "hinweis", "{hertz}"),
    ('oled.scroll_text(text="Sieg {pokall}")', "hinweis", "pokal"),
    ('oled.print_line(0, f"{{stern}} {{stren}}")', "hinweis", "{stren}"),
    ('oled.message("Hallo")', "hinweis", "LCD-Befehl"),
    ('oled.Menu("Start")', "hinweis", "keine Menüs"),
    ('oled.print_center(1, "x")', "hinweis", 'align="center"'),
])
def test_oled_pruefungen(zeile, art, stueck):
    b = [x for x in befunde(OLED_KOPF + zeile + "\n", art) if stueck in x["text"]]
    assert b and b[0]["zeile"] == 2, befunde(OLED_KOPF + zeile + "\n")


@pytest.mark.parametrize("zeile", [
    'oled.emoji("gluecklich")', 'oled.emoji("sauer", display=2)', 'oled.emoji(name)',
    'oled.print("Gut {herz} {ok}")', 'oled.scroll_text("Sieger {pokal}", size=3)',
    'oled.print_line(0, "Mitte", align="center", display=1)',
])
def test_oled_richtig_ohne_befund(zeile):
    code = OLED_KOPF + "name = 'herz'\n" + zeile + "\n"
    assert not [b for b in befunde(code) if b["art"] in ("fehler", "hinweis")], befunde(code)


def test_oled_beispiele_sauber():
    for f in sorted(glob.glob(os.path.join(ROOT, "examples", "*", "2[2-5]_oled_*.py"))):
        b = [x for x in befunde(open(f, encoding="utf-8").read()) if x["art"] == "fehler"]
        assert not b, (f, b)
