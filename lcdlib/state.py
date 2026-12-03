# lcdlib/state.py
# Gemeinsamer Zustand: das eine LCD, die eine Tastenverwaltung und der eine
# Navigator. Alle Module greifen hierüber darauf zu.

from .core.errors import LCDError
from .input.buttons import Buttons

lcd = None
buttons = Buttons()
nav = None
sound_event = None      # vom Modul lcdlib.sound gesetzt: f("fehler") usw.
_warned = [False]


def notify(name):
    """Melde-Ton auslösen, falls lcdlib.sound mit feedback() aktiv ist."""
    if sound_event is not None:
        sound_event(name)


def require_lcd():
    if lcd is None:
        raise LCDError("LCD ist noch nicht gestartet.\nZuerst lcdlib.init(...) aufrufen.")
    return lcd


def require_nav():
    require_lcd()
    if not buttons.is_configured() and not _warned[0]:
        _warned[0] = True
        print("LCD-Hinweis: Noch keine Tasten definiert (lcdlib.buttons(...)).\n"
              "Bedienung ist nur über lcdlib.press(...) möglich.")
    return nav
