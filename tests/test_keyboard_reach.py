# Jede Taste jeder Tastatur muss auf jeder Displaygröße NUR mit den
# Pfeiltasten erreichbar, sichtbar markiert und korrekt eingebbar sein.
import pytest

import lcdlib
from lcdlib import state
from lcdlib.core import glyphs
from lcdlib.input.cursor import CHAR, SPACE, DELETE, PREV, NEXT, SIGN, DOT
from lcdlib.menus.keyboard import Keyboard, NumberKeyboard
from tools import fake_machine

SIZES = [(8, 2), (16, 2), (20, 2), (16, 4), (20, 4), (40, 2)]


def setup(cols, rows):
    fake_machine.reset()
    emu = fake_machine.attach_lcd(cols, rows, 0x27)
    lcdlib.init(cols=cols, rows=rows, errors="raise")
    return emu


def path_to(cursor, target):
    """Kürzeste Folge von Pfeiltasten (Breitensuche über echte Bewegungen)."""
    start = (cursor.row, cursor.col, cursor.pref_x)
    seen = {start: []}
    queue = [start]
    while queue:
        st = queue.pop(0)
        if (st[0], st[1]) == target:
            return seen[st]
        for d in ("up", "down", "left", "right"):
            cursor.row, cursor.col, cursor.pref_x = st
            cursor.move(d)
            nst = (cursor.row, cursor.col, cursor.pref_x)
            if nst not in seen:
                seen[nst] = seen[st] + [d]
                queue.append(nst)
    return None


def all_keys(kb):
    return [(r, c) for r in range(len(kb.grid)) for c in range(len(kb.grid[r]))]


def check_visible(emu, kb, key, row):
    y = 1 + row - kb.top
    assert 1 <= y < emu.rows, "Auswahl außerhalb des Displays"
    for i, ident in enumerate(key.cells):
        x = key.x + i
        assert x < emu.cols, "Taste rechts außerhalb: {}".format(key)
        code = emu.codes(y)[x]
        shown = emu.glyph(code) if code < 8 else None
        assert shown == glyphs.get("inv:" + ident), \
            "Taste {} nicht markiert sichtbar (x={}, y={})".format(key, x, y)


@pytest.mark.parametrize("cols,rows", SIZES)
@pytest.mark.parametrize("kind", ["letters", "numbers", "numbers_full"])
def test_every_key_reachable_visible_and_works(cols, rows, kind):
    emu = setup(cols, rows)
    if kind == "letters":
        kb = Keyboard("T", max_length=99)
    elif kind == "numbers":
        kb = NumberKeyboard("N", max_length=99, as_string=True)
    else:
        kb = NumberKeyboard("N", min_value=-5, decimal=True, max_length=99)
    nav = state.nav
    nav.open(kb)
    nav.draw()
    expected_kinds = set()
    for (r, c) in all_keys(kb):
        key = kb.grid[r][c]
        expected_kinds.add(key.kind)
        # zurück zum Anfang, dann nur mit Pfeilen hin
        kb.cursor.reset()
        p = path_to(kb.cursor, (r, c))
        kb.cursor.reset()
        assert p is not None, "Taste {} nicht erreichbar".format(key)
        for d in p:
            state.buttons.inject(d)
            nav.step()
        assert kb.cursor.current() is key
        check_visible(emu, kb, key, r)
        if key.kind in (CHAR, SPACE, DELETE, SIGN, DOT):
            before = kb.value
            state.buttons.inject("ok")
            nav.step()
            if key.kind == CHAR:
                assert kb.value == before + key.value
            elif key.kind == SPACE:
                assert kb.value == before + " "
            elif key.kind == DELETE:
                assert kb.value == before[:-1]
    if kind == "letters":
        assert {CHAR, SPACE, DELETE, PREV, NEXT} <= expected_kinds
        letters = "".join(k.value for line in kb.grid for k in line if k.kind == CHAR)
        for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜß-":
            assert ch in letters, "Buchstabe {} fehlt".format(ch)
    else:
        digits = "".join(k.value for line in kb.grid for k in line if k.kind == CHAR)
        assert sorted(digits) == list("0123456789")
        assert {DELETE, PREV, NEXT} <= expected_kinds
        if kind == "numbers_full":
            assert {SIGN, DOT} <= expected_kinds
    # Eingabezeile nie breiter als das LCD und nichts außerhalb
    visible = {emu.offsets[r] + c for r in range(rows) for c in range(cols)}
    assert [a for a in range(128) if a not in visible and emu.ddram[a] != 0x20] == []
    nav.back()
    nav.step()
    lcdlib.deinit(clear=False)


def test_keyboard_on_one_row_lcd_gives_clear_error():
    setup(16, 1)
    lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
    with pytest.raises(lcdlib.LCDError) as e:
        lcdlib.input_text("X")
    assert "mindestens 2 Zeilen" in str(e.value)
    lcdlib.deinit(clear=False)


def test_custom_layout_too_wide_or_broken():
    setup(16, 2)
    lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
    kb = Keyboard("X", layout=["ABCDEFGHIJKLMNOPQRST", "{<} {>}"])
    with pytest.raises(lcdlib.LCDError) as e:
        kb.run()
    assert "breiter als das LCD" in str(e.value)
    kb = Keyboard("X", layout=["AB{SP", "{<} {>}"])
    with pytest.raises(lcdlib.LCDError):
        kb.run()
    kb = Keyboard("X", layout=["AB{XY}", "{<} {>}"])
    with pytest.raises(lcdlib.LCDError) as e:
        kb.run()
    assert "{SP}" in str(e.value)
    assert state.nav.stack == [] and state.nav.running == 0   # sauber aufgeräumt
    lcdlib.deinit(clear=False)


def test_min_length_ignores_trailing_spaces(rig):
    kb = Keyboard("X", min_length=3)
    kb.value = "A  "
    assert kb.validate() == "MIN 3 ZEICHEN"
    kb.value = "ABC"
    assert kb.validate() is None


EMAIL_LAYOUT = [
    "abcdefghijklmnop",
    "qrstuvwxyzäöü@._",
    "0123456789#=()$%",
    "{<}  {DEL}  {SP} {>}",
]


@pytest.mark.parametrize("cols,rows", [(16, 2), (20, 4), (16, 4)])
def test_custom_lowercase_layout_is_visible(cols, rows):
    emu = setup(cols, rows)
    kb = Keyboard("MAIL", max_length=99, layout=EMAIL_LAYOUT)
    nav = state.nav
    nav.open(kb)
    nav.draw()
    typed = ""
    for (r, c) in all_keys(kb):
        key = kb.grid[r][c]
        kb.cursor.reset()
        p = path_to(kb.cursor, (r, c))
        kb.cursor.reset()
        for d in p:
            state.buttons.inject(d)
            nav.step()
        check_visible(emu, kb, key, r)
        if key.kind == CHAR:
            state.buttons.inject("ok")
            nav.step()
            typed += key.value
    assert kb.value == typed
    assert "@" in typed and "a" in typed and "ä" in typed
    nav.back()
    nav.step()
    lcdlib.deinit(clear=False)


def test_every_printable_char_can_be_highlighted():
    for c in range(0x20, 0x7E):
        assert glyphs.get("inv:" + chr(c)) is not None, chr(c)
    for ch in "äöüßÄÖÜ°":
        assert glyphs.get("inv:" + ch) is not None, ch
