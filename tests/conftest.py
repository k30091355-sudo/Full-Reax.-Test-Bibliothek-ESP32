# Testumgebung: ersetzt "machine" durch den Emulator und die Uhr durch eine
# simulierte Uhr. Tastendrücke werden über ein Skript eingespeist, während
# blockierende Funktionen (menu.run(), input_text() ...) laufen.

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import fake_machine  # noqa: E402

sys.modules["machine"] = fake_machine

import pytest  # noqa: E402

import lcdlib  # noqa: E402
from lcdlib import state  # noqa: E402
from lcdlib.core import glyphs  # noqa: E402
from lcdlib.utils import timing  # noqa: E402

LABELS = {"bs_l": "{", "bs_r": "}", "space": "␣", "up": "↑", "down": "↓",
          "bar1": "1", "bar2": "2", "bar3": "3", "bar4": "4", "Ä": "Ä", "Ö": "Ö", "Ü": "Ü",
          "\\": "\\", "~": "~", "check": "✓", "heart": "♥"}
for _i in range(6):
    LABELS["bat" + str(_i)] = "B"


def glyph_map():
    m = {}
    for name, label in LABELS.items():
        g = glyphs.get(name)
        m[g] = label
        m[glyphs.get("inv:" + name)] = label
    for ch in glyphs._FONT:
        m[glyphs.get("inv:" + ch)] = ch
    return m


class Clock:
    def __init__(self):
        self.t = 1000

    def ticks_ms(self):
        return self.t


class Rig:
    """Hilfsobjekt für Tests."""

    def __init__(self, emu, clock):
        self.emu = emu
        self.clock = clock
        self.script = []
        self.steps = 0
        self.max_steps = 20000
        self.gmap = glyph_map()
        self.on_sleep = None        # Funktion(ms) nach jedem simulierten Warten

    def screen(self):
        return self.emu.screen_text(self.gmap)

    def show(self):
        return "\n".join("|" + l + "|" for l in self.screen())

    def keys(self, *names):
        """Tastendrücke für die nächste blockierende Funktion vormerken.
        Ein Eintrag kann auch eine Funktion sein (wird dann ausgeführt) oder
        ("wait", ms)."""
        self.script.extend(names)

    def fake_sleep(self, ms):
        self.clock.t += max(1, int(ms))
        self.steps += 1
        if self.steps > self.max_steps:
            raise RuntimeError("Endlosschleife? Skript: {}\n{}".format(self.script[:3], self.show()))
        if self.on_sleep is not None:
            self.on_sleep(ms)
        nav = state.nav
        active = (nav is not None and nav.running) or state.buttons.waiting
        if not active or not self.script:
            return
        item = self.script[0]
        if isinstance(item, tuple) and item[0] == "wait":
            if item[1] <= 0:
                self.script.pop(0)
            else:
                self.script[0] = ("wait", item[1] - ms)
            return
        if callable(item):
            try:
                item()
            except AttributeError:
                return          # Ansicht noch nicht offen -> später erneut
            self.script.pop(0)
            return
        self.script.pop(0)
        state.buttons.inject(item)


@pytest.fixture
def rig(request):
    marker = request.node.get_closest_marker("lcd")
    cols, rows = (marker.args if marker else (20, 4))
    fake_machine.reset()
    emu = fake_machine.attach_lcd(cols, rows, 0x27)
    clock = Clock()
    r = Rig(emu, clock)
    old = (timing.ticks_ms, timing.ticks_diff, timing.sleep_ms, timing.localtime)
    timing.ticks_ms = clock.ticks_ms
    timing.ticks_diff = lambda a, b: a - b
    timing.sleep_ms = r.fake_sleep
    timing.localtime = fake_machine.systemzeit       # Systemuhr wie auf dem ESP32
    state.buttons.__init__()
    lcdlib.init(cols=cols, rows=rows, address=0x27, sda=21, scl=22, errors="print")
    lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
    yield r
    timing.ticks_ms, timing.ticks_diff, timing.sleep_ms, timing.localtime = old
    lcdlib.deinit(clear=False)


def pytest_configure(config):
    config.addinivalue_line("markers", "lcd(cols, rows): Displaygröße für den Test")
