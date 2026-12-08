# lcdlib/core/errors.py
# Eigene, verständliche Fehlermeldungen der Bibliothek.
#
# Es gibt zwei Fehlermodi:
#   "print" (Standard): Die Meldung wird im REPL ausgegeben, das Programm
#                       läuft weiter und es wird NICHTS Falsches geschrieben.
#   "raise":            Es wird eine LCDError-Ausnahme ausgelöst.
#
# Schwere Fehler (z. B. LCD nicht gefunden bei init()) lösen eine Ausnahme
# aus – außer bei lcdlib.init(..., required=False): Dann läuft das Programm
# ohne Anzeige weiter (Ton, Tasten, Listen, Uhr funktionieren).


class LCDError(Exception):
    """Fehler der LCD-Bibliothek mit verständlichem deutschen Text."""

    def __init__(self, message):
        super().__init__("LCD ERROR: " + message)
        self.message = message


_state = {"mode": "print", "hook": None}   # hook: f() bei jeder Meldung (z. B. Ton)


def set_error_mode(mode):
    """Fehlermodus festlegen: "print" oder "raise"."""
    if mode not in ("print", "raise"):
        raise LCDError('Fehlermodus muss "print" oder "raise" sein.')
    _state["mode"] = mode


def get_error_mode():
    return _state["mode"]


def report(message, title="LCD ERROR"):
    """Leichten Fehler melden. Gibt False zurück (für 'return report(...)').
    title: Überschrift der Meldung (z. B. "TON-FEHLER")."""
    if _state["hook"] is not None:
        try:
            _state["hook"]()
        except Exception:
            pass
    if _state["mode"] == "raise":
        raise LCDError(message)
    print(title + ":")
    print(message)
    return False
