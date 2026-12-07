# Fehler-Hilfe: Erklärungen zu Abstürzen (lcdlib.run / lcdlib.explain)
import pytest

import lcdlib
from lcdlib import hilfe, sound, state
from lcdlib.core.errors import LCDError
from tools.fake_machine import PWM


def rule_id(kind, msg):
    r = hilfe.find_rule(kind, msg)
    return r[0] if r else None


@pytest.mark.parametrize("rule", hilfe.RULES, ids=[r[0] for r in hilfe.RULES])
def test_beispiel_passt_zur_eigenen_regel(rule):
    kind, _, msg = rule[3].partition(": ")
    assert rule_id(kind, msg) == rule[0]


# Meldungen, wie MicroPython (ESP32) sie wirklich schreibt
MICROPYTHON = [
    ("NameError", "name 'Zeit' isn't defined", "name"),
    ("NameError", "local variable referenced before assignment", "lokal"),
    ("TypeError", "function takes 1 positional arguments but 0 were given", "zu_wenig"),
    ("TypeError", "function missing 1 required positional arguments", "zu_wenig"),
    ("TypeError", "unexpected keyword argument 'secnds'", "keyword"),
    ("TypeError", "function doesn't take keyword arguments", "no_keyword"),
    ("TypeError", "unsupported types for __add__: 'int', 'NoneType'", "none_rechnen"),
    ("TypeError", "unsupported types for __lt__: 'NoneType', 'int'", "none_rechnen"),
    ("TypeError", "can't convert NoneType to int", "none_rechnen"),
    ("TypeError", "can't convert 'int' object to str implicitly", "text_zahl"),
    ("TypeError", "unsupported types for __add__: 'str', 'int'", "text_zahl"),
    ("TypeError", "unsupported types for __lt__: 'str', 'int'", "vergleich"),
    ("TypeError", "'int' object isn't callable", "aufruf"),
    ("TypeError", "'NoneType' object isn't callable", "aufruf"),
    ("TypeError", "'NoneType' object isn't subscriptable", "index_typ"),
    ("TypeError", "'int' object isn't iterable", "iterierbar"),
    ("TypeError", "object of type 'int' has no len()", "len"),
    ("TypeError", "'str' object doesn't support item assignment", "zuweisung"),
    ("AttributeError", "'module' object has no attribute 'crdits'", "attr_modul"),
    ("AttributeError", "'NoneType' object has no attribute 'value'", "attr_none"),
    ("AttributeError", "'Pin' object has no attribute 'valeu'", "attr"),
    ("ImportError", "no module named 'lcdlib'", "import_lcdlib"),
    ("ImportError", "no module named 'lcdlib.sound'", "import_lcdlib"),
    ("ImportError", "no module named 'machine'", "import_machine"),
    ("ImportError", "can't import name credits", "import_name"),
    ("ImportError", "no module named 'requests'", "import"),
    ("ValueError", "invalid syntax for integer with base 10: 'abc'", "int_text"),
    ("ValueError", "invalid pin", "pin"),
    ("ValueError", "too many values to unpack (expected 2)", "entpacken"),
    ("ValueError", "math domain error", "mathe"),
    ("ZeroDivisionError", "divide by zero", "null"),
    ("IndexError", "list index out of range", "index"),
    ("KeyError", "Signal", "key"),
    ("OSError", "[Errno 2] ENOENT", "datei"),
    ("OSError", "[Errno 19] ENODEV", "i2c_weg"),
    ("OSError", "[Errno 116] ETIMEDOUT", "timeout"),
    ("OSError", "[Errno 5] EIO", "eio"),
    ("OSError", "[Errno 28] ENOSPC", "voll"),
    ("OSError", "WiFi Out of Memory", "wlan_ram"),
    ("OSError", "[Errno 12] ENOMEM", "wlan_ram"),
    ("OSError", "[Errno 113] EHOSTUNREACH", "netz"),
    ("OSError", "[Errno 104] ECONNRESET", "netz"),
    ("MemoryError", "memory allocation failed, allocating 472 bytes", "ram"),
    ("RuntimeError", "maximum recursion depth exceeded", "rekursion"),
    ("KeyboardInterrupt", "", "stopp"),
    ("IndentationError", "unexpected indent", "einrueckung"),
    ("IndentationError", "unindent doesn't match any outer indent level", "einrueckung"),
    ("SyntaxError", "'break' outside loop", "break"),
    ("SyntaxError", "'continue' outside loop", "break"),
    ("SyntaxError", "'return' outside function", "return"),
    ("SyntaxError", "identifier redefined as global", "global"),
    ("SyntaxError", "invalid syntax", "syntax"),
    ("SyntaxError", "can't assign to expression", "syntax"),
    ("OverflowError", "overflow converting long int to machine word", "zu_gross"),
    ("LCDError", "Adresse 0x27 nicht gefunden.", "lcd"),
]


@pytest.mark.parametrize("kind,msg,expected", MICROPYTHON)
def test_micropython_meldungen(kind, msg, expected):
    assert rule_id(kind, msg) == expected
    text = "\n".join(hilfe.explain_text(kind, msg))
    assert text.startswith("Bedeutet: ") and "So behebst du es:" in text
    assert "{" not in text.replace("{zeit}", "")        # keine leeren Platzhalter


def test_unbekannter_fehler_hat_allgemeine_hilfe():
    text = hilfe.explain_text("FooError", "irgendwas")
    assert text[0].startswith("Bedeutet:") and "print()" in text[2]


def test_namen_werden_eingesetzt_und_vorgeschlagen():
    t = "\n".join(hilfe.explain_text("NameError", "name 'Ziet' isn't defined", ["Zeit", "Versuche"]))
    assert "„Ziet“" in t and "Meintest du: Zeit ?" in t
    t = "\n".join(hilfe.explain_text("NameError", "name 'sleep' isn't defined"))
    assert "from time import sleep" in t
    t = "\n".join(hilfe.explain_text("AttributeError", "'module' object has no attribute 'crdits'"))
    assert "Meintest du: credits" in t
    t = "\n".join(hilfe.explain_text("TypeError", "function takes 1 positional arguments but 0 were given"))
    assert "Sie braucht 1, bekommen hat sie 0." in t
    t = "\n".join(hilfe.explain_text("KeyError", "Signal"))
    assert "Signal" in t
    t = "\n".join(hilfe.explain_text("ImportError", "can't import name credits"))
    assert "„credits“" in t


def test_aehnliche_namen():
    assert hilfe.similar("Ziet", ["Zeit", "Ziel123"]) == ["Zeit"]
    assert hilfe.similar("versuche", ["Versuche"]) == ["Versuche"]
    assert hilfe.similar("ab", ["ac"]) == []                 # zu kurz zum Raten
    assert hilfe.similar("Training", ["Trainieren", "Trainings"]) == ["Trainings"]


MP_TRACEBACK = '''Traceback (most recent call last):
  File "<stdin>", line 258, in Trainieren
  File "<stdin>", line 221, in Training
  File "<stdin>", line 107, in Reax_Test
  File "lcdlib/ui/widgets.py", line 40, in message
TypeError: function takes 1 positional arguments but 0 were given
'''


def test_traceback_micropython_format():
    fr = hilfe.frames(MP_TRACEBACK)
    assert fr[0] == ("<stdin>", 258, "Trainieren") and len(fr) == 4
    f, line, func, in_lib = hilfe.where(MP_TRACEBACK)
    assert (line, func, in_lib) == (107, "Reax_Test", True)     # eigene Zeile, nicht lcdlib


def test_explain_mit_traceback_text():
    e = TypeError("function takes 1 positional arguments but 0 were given")
    text = hilfe.explain(e, tb=MP_TRACEBACK)
    assert "Wo:   Zeile 107, in Reax_Test" in text
    assert "Ursache ist" in text                                 # Fehler entstand in lcdlib


def test_rekursion_nennt_funktion():
    tb = "Traceback:\n" + '  File "<stdin>", line 5, in Training\n' * 10
    text = hilfe.explain(RuntimeError("maximum recursion depth exceeded"), tb=tb)
    assert "Wiederholt sich: Training" in text


def test_lcderror_ohne_doppeltes_praefix():
    text = lcdlib.explain(LCDError("Adresse 0x27 nicht gefunden."))
    assert "Was:  LCDError: Adresse 0x27" in text


def test_run_gibt_wert_zurueck(rig):
    assert lcdlib.run(lambda: 42) == 42


def test_run_erklaert_absturz(rig, capsys):
    Zeit = 5

    def Programm():
        return Ziet + 1      # noqa: F821  (absichtlicher Tippfehler)

    assert lcdlib.run(Programm, {"Zeit": Zeit}) is None
    out = capsys.readouterr().out
    assert "Traceback" in out                                   # Original bleibt sichtbar
    assert "FEHLER-HILFE" in out and "in Programm" in out
    assert "return Ziet + 1" in out                             # die Codezeile
    assert "Meintest du: Zeit ?" in out
    s = rig.screen()
    assert s[0].startswith("FEHLER") and s[1].startswith("Zeile ")
    assert s[2].startswith("NameError") and s[3].startswith("Details: Thonny")


def test_run_macht_ton_aus(rig, capsys):
    sound.init(pin=4)

    def Programm():
        lcdlib.tone(4, 440)                     # Dauerton ...
        raise ValueError("invalid pin")         # ... und Absturz

    lcdlib.run(Programm)
    assert PWM.active[4].duty_u16() == 0
    sound.deinit()


def test_run_stop_ist_kein_fehler(rig, capsys):
    def Programm():
        raise KeyboardInterrupt

    lcdlib.run(Programm)
    out = capsys.readouterr().out
    assert "gestoppt" in out and "FEHLER-HILFE" not in out


def test_run_ohne_lcd(rig, capsys):
    state.lcd = None
    lcdlib.run(lambda: 1 // 0)
    assert "ZeroDivisionError" in capsys.readouterr().out


def test_pc_wortlaut_nennt_fehlenden_wert():
    lines = hilfe.explain_text(
        "TypeError", "Frühstart_Trainning() missing 1 required positional argument: 'Zeit'")
    assert any("Es fehlt der Wert für: Zeit" in l for l in lines)


def test_gc_mem_free_im_simulator():
    import gc
    from tools import fake_machine
    fake_machine.install_micropython_time()
    assert gc.mem_free() > 0
