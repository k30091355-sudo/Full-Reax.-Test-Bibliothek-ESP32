# Tests: seltenere Wege durch die Tastaturen.
import pytest

import lcdlib
from lcdlib.core.errors import LCDError
from lcdlib.input.cursor import SPACE
from lcdlib.menus.keyboard import Keyboard, NumberKeyboard, _GridInput


def test_grid_input_base_defaults(rig):
    g = _GridInput("T", "", None, "invert", True)
    with pytest.raises(NotImplementedError):
        g.default_layout(20)
    assert g.removed_keys() == ()
    assert g.validate() is None and g.result_value() == ""


def test_empty_layout_is_error(rig):
    k = Keyboard(layout=["", ""])
    with pytest.raises(LCDError):
        k.build()


@pytest.mark.parametrize("style", ["blink", "underline"])
def test_keyboard_cursor_styles_and_start_keys(rig, style):
    k = Keyboard("NAME", cursor=style)
    k.set_cursor((1, 0))
    seen = []
    k.on_change = seen.append
    rig.keys("ok", "down", "ok", "up")
    k.draw(lcdlib.state.require_lcd())          # baut selbst, wenn nötig
    k.set_cursor(SPACE)                          # Neuaufbau mit Startauswahl
    k.set_cursor("Q")
    assert k.handle("x", "press") is False


def test_keyboard_message_cleared_by_move_and_tick(rig):
    k = Keyboard("N")
    k.handle("down", "press")                    # baut beim ersten Tastendruck
    k.flash("HALLO", ms=100)
    assert k.handle("right", "press") is not None and k.message is None
    k.flash("HALLO", ms=100)
    assert k.tick(rig.clock.t + 50) is False
    assert k.tick(rig.clock.t + 200) is True and k.message is None


def test_keyboard_validation_and_setters(rig):
    k = Keyboard(min_length=3)
    assert k.validate() == "MIN 3 ZEICHEN"
    k.set_delete(False)
    k.set_space(False)
    assert k.grid is None and SPACE in k.removed_keys()
    k.build()
    k.cursor.current = lambda: None
    assert k.handle("ok", "press") is False


def test_number_keyboard_details(rig):
    n = NumberKeyboard(min_value=-5, max_value=5, decimal=True, delete=False, min_length=2)
    n.set_min(-10)
    n.set_max(10)
    n.set_delete(False)
    assert n.grid is None
    n.value = "1.5"
    from lcdlib.input.cursor import DOT

    class K:
        kind = DOT
    n.add_char(K())
    assert n.value == "1.5"                      # zweiter Punkt wird ignoriert
    n.value = "1"
    assert n.validate() == "MIN 2 ZIFFERN"
    n.min_length = 0
    n.value = "-20"
    assert n.validate() == "MIN -10"
    n.value = "1.2.3"
    assert n.number() is None and n.validate() == "UNGÜLTIG"
    n.value = "7"
    assert n.get_value() == 7.0
