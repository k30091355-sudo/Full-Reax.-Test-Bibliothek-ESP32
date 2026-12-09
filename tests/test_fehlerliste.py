# Die durchsuchbare Fehlerliste docs/fehlerliste.html:
# - Daten passen zu lcdlib/hilfe.py (jede Regel, jede Erklärung)
# - die Suche im Browser findet dieselbe Regel wie lcdlib.hilfe.find_rule
#   (nur wenn Node.js + Playwright installiert sind, sonst übersprungen)
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
HTML = os.path.join(ROOT, "docs", "fehlerliste.html")
TSV = os.path.join(ROOT, "tests", "daten", "micropython_fehler.tsv")

from lcdlib import hilfe  # noqa: E402


def daten():
    text = open(HTML, encoding="utf-8").read()
    m = re.search(r"const DATEN = (\{.*?\});\n", text, re.S)
    assert m, "Daten-Block fehlt in docs/fehlerliste.html"
    return json.loads(m.group(1).replace("<\\/", "</"))


def test_jede_regel_in_der_liste():
    d = daten()
    ids = [r["id"] for r in d["regeln"]]
    assert ids == [r[0] for r in hilfe.RULES]
    for r in d["regeln"]:
        assert r["bedeutet"].strip(), r["id"]
        assert r["loesungen"], r["id"]
        assert r["beispiel"]
    assert d["alias"] == dict(hilfe._ALIAS)


def test_bibliotheks_meldungen_in_der_liste():
    d = daten()
    gruppen = {m["gruppe"] for m in d["meldungen"]}
    assert len(d["meldungen"]) > 50
    for teil in ("LCD", "OLED", "Ton"):
        assert any(teil in g for g in gruppen), (teil, gruppen)


def test_kein_skript_ende_im_text():
    # "</script>" in einer Meldung würde die Seite kaputt machen
    text = open(HTML, encoding="utf-8").read()
    assert text.count("</script>") == text.count("<script")


def _faelle():
    out = []
    with open(TSV, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            _, kind, msg = (line.rstrip("\n").split("\t") + [""])[:3]
            out.append((kind, msg))
    out += [("OSError", "[Errno 116] ETIMEDOUT"), ("OSError", "116"), ("OSError", "-202"),
            ("KeyError", "'x'"), ("ImportError", "no module named 'abc'"),
            ("UnicodeError", ""), ("ZeroDivisionError", "divide by zero"),
            ("LCDError", "Keine Antwort vom LCD an Adresse 0x27.")]
    return [[k, m, (hilfe.find_rule(k, m) or [None])[0]] for k, m in out]


TRACEBACKS = [
    'Traceback (most recent call last):\n  File "main.py", line 7, in Start\n'
    "TypeError: can't convert float to int",
    'Traceback (most recent call last):\n  File "<stdin>", line 1\nNameError: name \'x\' isn\'t defined\n',
    "OSError: [Errno 19] ENODEV",
    "ValueError",
]


def _node_mit_playwright():
    node = shutil.which("node")
    if not node:
        return None
    r = subprocess.run([node, "-e", "require('playwright')"], capture_output=True, timeout=60)
    return node if r.returncode == 0 else None


SKRIPT = r"""
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const daten = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 420, height: 900}});
  const fehler = [];
  p.on('pageerror', e => fehler.push(e.message));
  await p.goto('file://' + process.argv[2]);
  const regeln = await p.evaluate(f => f.map(([k, m]) => {
      const r = regelFinden(k, m); return r ? r.id : null; }), daten.faelle);
  const letzte = await p.evaluate(t => t.map(letzteMeldung), daten.tracebacks);
  const suche = {};
  for (const t of daten.suchen) {
    await p.fill('#q', t);
    suche[t] = await p.evaluate(() => ({
      anzahl: document.querySelectorAll('.card').length,
      genau: (document.querySelector('.card.treffer') || {}).innerText || ''}));
  }
  await b.close();
  console.log(JSON.stringify({regeln, letzte, suche, fehler}));
})();
"""


@pytest.fixture(scope="module")
def browser(tmp_path_factory):
    node = _node_mit_playwright()
    if not node:
        pytest.skip("Node.js mit Playwright fehlt")
    tmp = tmp_path_factory.mktemp("liste")
    faelle = _faelle()
    suchen = ["TypeError: can't convert float to int", "OSError: 116", "Kontrast",
              "LCD ERROR:\nKeine Antwort vom LCD an Adresse 0x27.", "xyzqqq", "menü"]
    (tmp / "daten.json").write_text(json.dumps(
        {"faelle": faelle, "tracebacks": TRACEBACKS, "suchen": suchen}), encoding="utf-8")
    (tmp / "pruefe.js").write_text(SKRIPT, encoding="utf-8")
    r = subprocess.run([node, str(tmp / "pruefe.js"), HTML, str(tmp / "daten.json")],
                       capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    return faelle, json.loads(r.stdout.strip().splitlines()[-1])


def test_browser_findet_dieselbe_regel_wie_python(browser):
    faelle, erg = browser
    assert len(faelle) > 100
    abweichend = [(f, js) for f, js in zip(faelle, erg["regeln"]) if f[2] != js]
    assert not abweichend, abweichend[:5]
    assert erg["fehler"] == []


def test_browser_liest_die_letzte_zeile_wie_python(browser):
    _, erg = browser
    for text, js in zip(TRACEBACKS, erg["letzte"]):
        assert list(js) == list(hilfe._letzte_meldung(text)), text


def test_browser_suche(browser):
    _, s = browser
    s = s["suche"]
    assert "float" in s["TypeError: can't convert float to int"]["genau"]
    assert s["OSError: 116"]["genau"]
    assert "Keine Antwort vom LCD" in s["LCD ERROR:\nKeine Antwort vom LCD an Adresse 0x27."]["genau"]
    assert s["Kontrast"]["anzahl"] >= 1
    assert s["menü"]["anzahl"] >= 1
    assert s["xyzqqq"]["anzahl"] == 0
