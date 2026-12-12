# Tests: Buchstabentastatur und Zahlentastatur
import pytest

import lcdlib
from lcdlib import state
from lcdlib.core import glyphs
from lcdlib.input.cursor import parse_layout, GridCursor, CHAR, DELETE, PREV, NEXT, SPACE
from lcdlib.menus.keyboard import LETTERS_20, LETTERS_16, NUMBERS_20, NUMBERS_16


@pytest.mark.parametrize("layout,width", [(LETTERS_20, 20), (LETTERS_16, 16),
                                          (NUMBERS_20, 20), (NUMBERS_16, 16)])
def test_layouts_fit_display(layout, width):
    grid = parse_layout(layout)
    for row in grid:
        for k in row:
            assert k.x + k.w <= width
        xs = [k.x for k in row]
        assert xs == sorted(xs)
        # keine überlappenden Tasten
        for a, b in zip(row, row[1:]):
            assert a.x + a.w <= b.x


@pytest.mark.parametrize("layout", [LETTERS_20, LETTERS_16])
def test_letter_keyboard_contains_required_keys(layout):
    grid = parse_layout(layout)
    chars = [k.value for row in grid for k in row if k.kind == CHAR]
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜß-":
        assert ch in chars
    for d in "0123456789":
        assert d not in chars          # Zahlen sind eine eigene Tastatur
    kinds = [k.kind for row in grid for k in row]
    assert kinds.count(SPACE) == 1 and kinds.count(DELETE) == 1
    assert kinds.count(PREV) == 1 and kinds.count(NEXT) == 1
    # Pfeile nur mit je 2 Strichen
    prev = [k for row in grid for k in row if k.kind == PREV][0]
    nxt = [k for row in grid for k in row if k.kind == NEXT][0]
    assert prev.cells == ["<", "-", "-"] and nxt.cells == ["-", "-", ">"]


def test_all_letters_reachable_by_navigation():
    grid = parse_layout(LETTERS_20)
    c = GridCursor(grid)
    seen = set()
    for _ in range(4):
        for _ in range(30):
            seen.add((c.current().kind, c.current().value))
            c.right()
        c.down()
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜß-":
        assert (CHAR, ch) in seen
    # hoch/runter in derselben Spalte
    c = GridCursor(grid)
    c.select("C")
    c.down()
    assert c.current().value == "W"
    c.down()
    assert c.current().kind == PREV        # "<--" liegt unter W
    c.up()
    c.up()
    assert c.current().value == "C"


def test_cursor_never_on_empty_cells():
    grid = parse_layout(LETTERS_20)
    c = GridCursor(grid)
    for move in ["down", "down", "right", "right", "up", "left", "down"] * 20:
        c.move(move)
        assert c.current() is not None


def test_type_name_with_delete_and_space(rig):
    kb = lcdlib.Keyboard("NAME", max_length=10)

    def sel(v, kind=CHAR):
        return lambda: kb.cursor.select(v, kind) or kb.refresh()
    shots = []
    rig.keys(sel("M"), "ok", sel("A"), "ok", sel("X"), "ok",
             lambda: shots.append(rig.screen()),
             sel(None, SPACE), "ok", sel("Ü"), "ok", sel(None, DELETE), "ok", "ok",
             lambda: shots.append(rig.screen()),
             sel(None, NEXT), "ok")
    res = kb.run()
    assert res == ("next", "MAX")
    assert shots[0][0].startswith("NAME:MAX_")
    assert shots[0][0].endswith("3/10")
    assert shots[1][0].startswith("NAME:MAX")


def test_selected_key_is_inverted(rig):
    kb = lcdlib.Keyboard("X")
    seen = {}

    def look():
        seen["A"] = rig.emu.glyph(rig.emu.codes(1)[0])
        seen["buf"] = state.lcd.renderer.buf[1][0]
    rig.keys(look, "down", "down", lambda: seen.update(prev=list(state.lcd.renderer.buf[3][0:3])),
             "right", lambda: seen.update(nxt=list(state.lcd.renderer.buf[3][17:20]),
                                          prev2=list(state.lcd.renderer.buf[3][0:3])),
             "left", "ok")
    assert kb.run()[0] == "prev"
    assert seen["buf"] == "inv:A"
    assert seen["A"] == glyphs.get("inv:A")
    # der ganze Pfeil ist markiert (alle 3 Zellen)
    assert seen["prev"] == ["inv:<", "inv:-", "inv:-"]
    assert seen["nxt"] == ["inv:-", "inv:-", "inv:>"]
    # alte Markierung ist verschwunden
    assert seen["prev2"] == [0x3C, 0x2D, 0x2D]


def test_max_length_and_min_length(rig):
    kb = lcdlib.Keyboard("CODE", max_length=2, min_length=2, allow_empty=False)
    shots = []
    rig.keys(lambda: kb.cursor.select(None, NEXT), "ok", lambda: shots.append(rig.screen()[0]),
             lambda: kb.cursor.select("A"), "ok", "ok", "ok",
             lambda: shots.append(rig.screen()[0]),
             lambda: kb.cursor.select(None, NEXT), "ok")
    assert kb.run() == ("next", "AA")
    assert shots[0].startswith("EINGABE FEHLT")
    assert shots[1].startswith("MAX 2 ZEICHEN")


def test_input_text_cancel_returns_none(rig):
    rig.keys("down", "down", "ok")          # auf <-- und OK
    assert lcdlib.input_text("NAME", back=True) is None


def test_input_text_has_no_back_arrow(rig):
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "down", "down", "ok")   # --> mit leerem Text
    assert lcdlib.input_text("NAME") == ""
    assert "<--" not in shots[0][3] and shots[0][3].endswith("-->")


def test_left_right_wrap_in_same_row():
    grid = parse_layout(LETTERS_20)
    c = GridCursor(grid)
    c.select("A")
    c.left()
    assert c.row == 0 and c.current().value == "T"
    c.right()
    assert c.row == 0 and c.current().value == "A"
    c.select("U")
    c.left()
    assert c.row == 1 and c.current().kind == DELETE
    c.right()
    assert c.row == 1 and c.current().value == "U"


def test_password_masked(rig):
    kb = lcdlib.Keyboard("PASS", password=True)
    shots = []
    rig.keys("ok", "right", "ok", lambda: shots.append(rig.screen()[0]),
             lambda: kb.cursor.select(None, NEXT), "ok")
    assert kb.run() == ("next", "AB")
    assert shots[0].startswith("PASS:**_")


def test_keyboard_without_space_and_delete(rig):
    kb = lcdlib.Keyboard("T", space=False, delete=False)
    kb.build()
    kinds = [k.kind for row in kb.grid for k in row]
    assert SPACE not in kinds and DELETE not in kinds


@pytest.mark.lcd(16, 2)
def test_keyboard_16x2_scrolls_rows(rig):
    kb = lcdlib.Keyboard("NAME")
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "down",
             lambda: shots.append(rig.screen()), "down",
             lambda: shots.append(rig.screen()), "ok")
    assert kb.run() == ("prev", "")
    assert shots[0][1].startswith("ABCDEFGHIJKLMNOP")
    assert shots[1][1].startswith("QRSTUVWXYZÄÖÜß-")
    assert shots[2][1].startswith("<--  {}      -->")


def test_keyboard_set_value_and_get_value(rig):
    kb = lcdlib.Keyboard("NAME")
    kb.set_value("ANNA")
    kb.set_max_length(6)
    kb.set_cursor("Z")
    rig.keys("ok", lambda: kb.cursor.select(None, NEXT), "ok")
    assert kb.run() == ("next", "ANNAZ")
    assert kb.get_value() == "ANNAZ"


def test_custom_layout(rig):
    kb = lcdlib.Keyboard("JN")
    kb.set_layout(["JN", "{<}{DEL}{>}"])
    rig.keys("right", "ok", "down", "right", "right", "ok")
    assert kb.run() == ("next", "N")


# ---------------------------------------------------------- Zahlentastatur
def test_number_keyboard_layout_is_own(rig):
    nk = lcdlib.NumberKeyboard("ALTER", min_value=1, max_value=99)
    nk.build()
    chars = [k.value for row in nk.grid for k in row if k.kind == CHAR]
    assert chars == list("0123456789")
    kinds = [k.kind for row in nk.grid for k in row]
    assert DELETE in kinds and PREV in kinds and NEXT in kinds


def test_input_number_with_range(rig):
    shots = []

    def sel(v, kind=CHAR):
        def f():
            nk = state.nav.current()
            nk.cursor.select(v, kind)
        return f
    rig.keys(sel("1"), "ok", sel("2"), "ok", sel("0"), "ok",
             lambda: shots.append(rig.screen()[0]),
             sel(None, NEXT), "ok", lambda: shots.append(rig.screen()[0]),
             sel(None, DELETE), "ok", sel(None, NEXT), "ok")
    assert lcdlib.input_number("ALTER", min_value=1, max_value=99) == 12
    assert shots[0].startswith("ALTER:120_")
    assert shots[1].startswith("MAX 99")


def test_number_max_length(rig):
    shots = []
    rig.keys("ok", "ok", "ok", lambda: shots.append(rig.screen()[0]),
             lambda: state.nav.current().cursor.select(None, NEXT), "ok")
    assert lcdlib.input_number("N", max_length=2) == 0
    assert shots[0].startswith("MAX 2 ZIFFERN")


def test_number_decimal_and_negative(rig):
    def sel(v, kind=CHAR):
        return lambda: state.nav.current().cursor.select(v, kind)
    from lcdlib.input.cursor import SIGN, DOT
    rig.keys(sel("3"), "ok", sel(None, DOT), "ok", sel("5"), "ok", sel(None, SIGN), "ok",
             sel(None, NEXT), "ok")
    nk = lcdlib.NumberKeyboard("T", min_value=-20, max_value=50, decimal=True)
    assert lcdlib.run(nk) == ("next", -3.5)


def test_number_empty_not_allowed(rig):
    shots = []
    rig.keys(lambda: state.nav.current().cursor.select(None, NEXT), "ok",
             lambda: shots.append(rig.screen()[0]),
             lambda: state.nav.current().cursor.select("7"), "ok",
             lambda: state.nav.current().cursor.select(None, NEXT), "ok")
    assert lcdlib.input_number("X") == 7
    assert shots[0].startswith("EINGABE FEHLT")


def test_input_pin_keeps_leading_zero(rig):
    def sel(v, kind=CHAR):
        return lambda: state.nav.current().cursor.select(v, kind)
    shots = []
    rig.keys(sel("0"), "ok", sel("8"), "ok", sel("1"), "ok", sel("5"), "ok",
             lambda: shots.append(rig.screen()[0]), sel(None, NEXT), "ok")
    assert lcdlib.input_pin("PIN", 4) == "0815"
    assert shots[0].startswith("PIN:****")


@pytest.mark.lcd(16, 2)
def test_number_keyboard_16x2(rig):
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "right", "ok", "down",
             lambda: shots.append(rig.screen()), "right", "ok")
    assert lcdlib.input_number("ANZAHL") == 1
    assert shots[0][1].startswith("0123456789")
    assert shots[1][1].strip() == "-->"
