# Zufallstest: tausende zufällige LCD-Befehle. Nach jedem Schritt muss der
# LCD-Emulator (dekodiert die echten I²C-Bytes) genau das zeigen, was ein
# einfaches Modell erwartet – in allen Displaygrößen.
import random

import pytest

import lcdlib
from lcdlib import state
from lcdlib.core import glyphs
from tools import fake_machine

ALPHA = "ABCxyz 0189-.:äöüßÄÖÜ°\\~"
ROM = {"ä": 0xE1, "ö": 0xEF, "ü": 0xF5, "ß": 0xE2, "°": 0xDF}
GLYPH_CHARS = "ÄÖÜ\\~"
FALLBACK = {"Ä": 0xE1, "Ö": 0xEF, "Ü": 0xF5, "\\": 0x2F, "~": 0x2D}
SIZES = [(16, 2), (20, 4), (16, 4), (20, 2), (8, 2), (40, 2)]


def check(emu, model, pinned):
    patterns = {glyphs.get(c): c for c in GLYPH_CHARS}
    r = state.lcd.renderer
    for y, row in enumerate(model):
        codes = emu.codes(y)
        for x, ch in enumerate(row):
            code = codes[x]
            # 1) Emulator == Schattenpuffer der Bibliothek
            assert r.shadow[y][x] == code, (x, y)
            # 2) Emulator == erwarteter Text
            if ch in GLYPH_CHARS:
                if code < 8:
                    assert code not in pinned, "überschreibt reservierten Platz"
                    assert patterns.get(emu.glyph(code)) == ch, (x, y, ch)
                else:
                    assert code == FALLBACK[ch], (x, y, ch, hex(code))
            elif ch in ROM:
                assert code == ROM[ch], (x, y, ch)
            else:
                assert code == ord(ch), (x, y, ch, code)
    for s, pat in pinned.items():
        assert emu.glyph(s) == bytes(pat), "reserviertes Zeichen verändert"


@pytest.mark.parametrize("cols,rows", SIZES)
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_random_operations(cols, rows, seed, monkeypatch):
    from lcdlib.utils import timing
    monkeypatch.setattr(timing, "sleep_ms", lambda ms: None)
    rnd = random.Random(seed * 100 + cols + rows)
    fake_machine.reset()
    emu = fake_machine.attach_lcd(cols, rows, 0x27)
    lcdlib.init(cols=cols, rows=rows, errors="raise")
    model = [[" "] * cols for _ in range(rows)]
    pinned = {}
    held = False
    for _ in range(250):
        op = rnd.random()
        if op < 0.55:
            x, y = rnd.randrange(cols), rnd.randrange(rows)
            s = "".join(rnd.choice(ALPHA) for _ in range(rnd.randint(1, cols)))
            lcdlib.print_at(x, y, s)
            for i, ch in enumerate(s[:cols - x]):
                model[y][x + i] = ch
        elif op < 0.62:
            lcdlib.clear()
            model = [[" "] * cols for _ in range(rows)]
        elif op < 0.70:
            y = rnd.randrange(rows)
            lcdlib.clear_line(y)
            model[y] = [" "] * cols
        elif op < 0.76:
            slot = rnd.randrange(8)
            pat = [rnd.randrange(32) for _ in range(8)]
            lcdlib.create_char(slot, pat)
            pinned[slot] = pat
        elif op < 0.80 and pinned:
            slot = rnd.choice(list(pinned))
            lcdlib.free_char(slot)
            del pinned[slot]
        elif op < 0.85:
            lcdlib.reinit()
        elif op < 0.92:
            if held:
                lcdlib.release()
            else:
                lcdlib.hold()
            held = not held
        else:
            emu.fail_next = rnd.randint(0, 2)      # I²C-Störungen
            lcdlib.print_at(0, 0, model[0][0])
        if not held:
            check(emu, model, pinned)
    if held:
        lcdlib.release()
    check(emu, model, pinned)
    lcdlib.deinit(clear=False)
