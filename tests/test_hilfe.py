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
    ("SyntaxError", "can't assign to expression", "zuweisung_syntax"),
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


# ---------------------------------------------------------------------------
# JEDER Fehler bekommt eine passende Erklärung
# ---------------------------------------------------------------------------
import builtins   # noqa: E402
import os         # noqa: E402

from tests.daten.fehler_korpus import FAELLE   # noqa: E402

ALLGEMEIN = "Das Programm ist an dieser Stelle abgebrochen"
DATEN = os.path.join(os.path.dirname(__file__), "daten")


def _mp_meldungen():
    out = []
    with open(os.path.join(DATEN, "micropython_fehler.tsv"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            nr, kind, msg = (line.rstrip("\n").split("\t") + [""])[:3]
            out.append((int(nr), kind, msg))
    return out


def _gut(kind, msg):
    text = "\n".join(hilfe.explain_text(kind, msg))
    assert ALLGEMEIN not in text, (kind, msg)
    assert text.startswith("Bedeutet: ") and "So behebst du es:" in text
    assert "{" not in text.replace("{zeit}", ""), text
    return text


@pytest.mark.parametrize("nr, kind, msg", _mp_meldungen(),
                         ids=["mp{}".format(x[0]) for x in _mp_meldungen()])
def test_jede_echte_micropython_meldung(nr, kind, msg):
    assert hilfe.find_rule(kind, msg) is not None, (nr, kind, msg, FAELLE[nr])
    _gut(kind, msg)


@pytest.mark.parametrize("nr", range(len(FAELLE)))
def test_jeder_fall_am_pc(nr):
    try:
        exec(FAELLE[nr], {})
    except BaseException as e:      # noqa: B036 – auch SystemExit/KeyboardInterrupt
        text = hilfe.explain(e)
        assert ALLGEMEIN not in text, (FAELLE[nr], type(e).__name__, str(e))
        assert "FEHLER-HILFE" in text and "So behebst du es:" in text


# Alle eingebauten Fehlerarten von MicroPython (ESP32)
MICROPYTHON_ARTEN = [
    "ArithmeticError", "AssertionError", "AttributeError", "BaseException", "EOFError",
    "Exception", "GeneratorExit", "ImportError", "IndentationError", "IndexError", "KeyError",
    "KeyboardInterrupt", "LookupError", "MemoryError", "NameError", "NotImplementedError",
    "OSError", "OverflowError", "RuntimeError", "StopAsyncIteration", "StopIteration",
    "SyntaxError", "SystemExit", "TypeError", "UnicodeError", "ValueError", "ViperTypeError",
    "ZeroDivisionError", "CancelledError", "TimeoutError", "LCDError",
]


@pytest.mark.parametrize("kind", MICROPYTHON_ARTEN)
def test_jede_micropython_fehlerart(kind):
    assert hilfe.find_rule(kind, "") is not None
    _gut(kind, "")


def _pc_arten():
    out = []
    for name in dir(builtins):
        t = getattr(builtins, name)
        if isinstance(t, type) and issubclass(t, BaseException) and not issubclass(t, Warning):
            out.append(name)
    return out


@pytest.mark.parametrize("name", _pc_arten())
def test_jede_pc_fehlerart(name):
    t = getattr(builtins, name)
    try:
        e = t()
    except TypeError:
        pytest.skip("braucht Werte")
    assert ALLGEMEIN not in hilfe.explain(e), name


def test_eigene_fehlerklasse_wie_grundart():
    class SensorFehler(OSError):
        pass

    text = hilfe.explain(SensorFehler(19))
    assert "SensorFehler" in text and "I²C-Gerät" in text


@pytest.mark.parametrize("msg, regel", [
    ("2", "datei"), ("116", "timeout"), ("-202", "dns"), ("(116, 'ETIMEDOUT')", "timeout"),
    ("118", "netz"), ("[Errno 12] ENOMEM", "wlan_ram"), ("16", "besetzt"),
])
def test_oserror_nur_mit_zahl(msg, regel):
    assert rule_id("OSError", msg) == regel


@pytest.mark.parametrize("kind, msg, regel", [
    ("TypeError", "unsupported types for __mul__: 'str', 'str'", "rechnen"),
    ("TypeError", "unsupported types for __sub__: 'list', 'list'", "rechnen"),
    ("TypeError", "can't convert float to int", "float_int"),
    ("TypeError", "object with buffer protocol required", "puffer"),
    ("AttributeError", "'function' object has no attribute 'value'", "attr_funktion"),
    ("ValueError", "frequency must be from 1Hz to 40MHz", "pwm_freq"),
    ("ValueError", "Tempo muss eine Zahl sein, z. B. 120", "lib_deutsch"),
    ("ValueError", "arg is an empty sequence", "leer"),
    ("OSError", "Wifi Internal Error", "wlan"),
    ("SyntaxError", "positional arg after keyword arg", "parameter"),
    ("SyntaxError", "unindent doesn't match any outer indent level", "einrueckung_syntax"),
    ("FileNotFoundError", "[Errno 2] No such file or directory: 'x'", "datei"),
])
def test_neue_regeln(kind, msg, regel):
    assert rule_id(kind, msg) == regel


# ---------------------------------------------------------------------------
# Automatisch erklären (ohne lcdlib.run) und lcdlib.erklaere / warum
# ---------------------------------------------------------------------------
def test_fehler_im_menue_wird_automatisch_erklaert(rig, capsys):
    def Spiel():
        return Ziet + 1         # noqa: F821  (absichtlicher Tippfehler)

    m = lcdlib.Menu("Start")
    m.add("Spiel", Spiel)
    rig.keys("ok")
    with pytest.raises(NameError):
        m.run()                 # der Fehler geht danach normal weiter
    out = capsys.readouterr().out
    assert out.count("FEHLER-HILFE") == 1
    assert "in Spiel" in out and "return Ziet + 1" in out
    assert "Python kennt den Namen „Ziet“ nicht" in out
    assert "Original-Meldung" in out
    assert isinstance(state.letzter, NameError)


def test_fehler_in_tastenfunktion_wird_erklaert(rig, capsys):
    def taste():
        [1, 2][5]

    lcdlib.on_button("ok", taste)
    lcdlib.press("ok")
    with pytest.raises(IndexError):
        lcdlib.update()
    assert "Die Liste (oder der Text) hat weniger" in capsys.readouterr().out


def test_kein_doppelter_text_mit_run(rig, capsys):
    def Spiel():
        return 1 // 0

    def Start():
        m = lcdlib.Menu("Start")
        m.add("Spiel", Spiel)
        rig.keys("ok")
        m.run()

    lcdlib.run(Start, globals())
    out = capsys.readouterr().out
    assert out.count("FEHLER-HILFE") == 1 and "Traceback" in out
    assert out.index("Traceback") < out.index("FEHLER-HILFE")   # wie bisher: erst Python


def test_fehlerhilfe_abschalten(rig, capsys):
    lcdlib.fehlerhilfe(False)
    try:
        m = lcdlib.Menu("Start")
        m.add("x", lambda: 1 // 0)
        rig.keys("ok")
        with pytest.raises(ZeroDivisionError):
            m.run()
        assert "FEHLER-HILFE" not in capsys.readouterr().out
    finally:
        lcdlib.fehlerhilfe(True)


def test_erklaere_text_und_fehler(capsys):
    lcdlib.erklaere("Traceback (most recent call last):\n  File \"main.py\", line 12, in Start\n"
                    "NameError: name 'zeit' isn't defined")
    out = capsys.readouterr().out
    assert "Zeile 12, in Start" in out and "„zeit“" in out
    try:
        int("abc")
    except ValueError as e:
        lcdlib.erklaere(e)
    assert "int() oder float()" in capsys.readouterr().out
    lcdlib.erklaere("das ist keine Meldung")
    assert "keine Fehlermeldung" in capsys.readouterr().out
    assert "int() oder float()" in lcdlib.explain("ValueError: invalid syntax for integer with base 10")


def test_warum(capsys):
    state.letzter = None
    lcdlib.warum()
    assert "Noch kein Fehler" in capsys.readouterr().out
    state.letzter = KeyError("Signal")
    lcdlib.warum()
    assert "Eintrag" in capsys.readouterr().out
    state.letzter = None
