# Tests: Tastenverwaltung (Entprellung, gedrückt, gehalten, Wiederholung)
import pytest

import lcdlib
from lcdlib import state
from lcdlib.core.errors import LCDError
from tools.fake_machine import Pin


def press_raw(rig, pin, ms):
    Pin.set_level(pin, 0)          # Pull-up: gedrückt = 0
    for _ in range(ms // 5):
        rig.clock.t += 5
        state.buttons.update()


def release_raw(rig, pin, ms=60):
    Pin.set_level(pin, 1)
    for _ in range(ms // 5):
        rig.clock.t += 5
        state.buttons.update()


def test_debounce_single_press(rig):
    # Prellen: schnelles Wackeln darf nur EINEN Druck ergeben
    for level in (0, 1, 0, 1, 0):
        Pin.set_level(33, level)
        rig.clock.t += 2
        state.buttons.update()
    press_raw(rig, 33, 60)
    release_raw(rig, 33)
    events = []
    while True:
        e = state.buttons.event()
        if e is None:
            break
        events.append(e)
    assert events.count(("down", "press")) == 1
    assert ("down", "release") in events


def test_pressed_released_flags(rig):
    # Standard: Druck zählt erst beim Loslassen
    press_raw(rig, 27, 50)
    assert not lcdlib.button_pressed("ok")
    assert lcdlib.button_held("ok")
    release_raw(rig, 27)
    assert lcdlib.button_pressed("ok")
    assert not lcdlib.button_pressed("ok")        # nur einmal
    assert lcdlib.button_released("ok")
    assert not lcdlib.button_held("ok")


def test_pressed_released_flags_on_press(rig):
    lcdlib.step_on_release(False)
    press_raw(rig, 27, 50)
    assert lcdlib.button_pressed("ok")
    assert not lcdlib.button_pressed("ok")        # nur einmal
    assert lcdlib.button_held("ok")
    release_raw(rig, 27)
    assert lcdlib.button_released("ok")
    assert not lcdlib.button_held("ok")


def test_hold_without_repeat_on_release(rig):
    # Standard: Halten erzeugt keine Wiederholung, nur EINEN Druck am Ende
    state.buttons.clear()
    press_raw(rig, 32, 1500)
    kinds = [k for (n, k) in state.buttons.queue if n == "up"]
    assert "press" not in kinds and "repeat" not in kinds
    assert "hold" in kinds
    release_raw(rig, 32)
    kinds = [k for (n, k) in state.buttons.queue if n == "up"]
    assert kinds.count("press") == 1
    assert kinds[-2:] == ["press", "release"]


def test_menu_steps_only_on_release(rig):
    m = lcdlib.Menu("Test")
    for name in ("A", "B", "C", "D"):
        m.add(name, lambda: None)
    state.nav.open(m)

    def hold(level, ms):
        Pin.set_level(33, level)
        for _ in range(ms // 5):
            rig.clock.t += 5
            lcdlib.update()

    hold(0, 1500)                 # "runter" lange halten
    assert m.index == 0           # noch nichts passiert
    hold(1, 60)                   # loslassen
    assert m.index == 1           # genau ein Schritt
    hold(0, 60)
    hold(1, 60)
    assert m.index == 2


def test_hold_and_repeat(rig):
    lcdlib.step_on_release(False)
    state.buttons.clear()
    press_raw(rig, 32, 1500)
    kinds = [k for (n, k) in state.buttons.queue if n == "up"]
    assert kinds[0] == "press"
    assert "hold" in kinds
    assert kinds.count("repeat") >= 5
    assert lcdlib.button_held("up", 1000)
    release_raw(rig, 32)


def test_repeat_disabled(rig):
    lcdlib.set_repeat(enabled=False)
    state.buttons.clear()
    press_raw(rig, 32, 1500)
    assert not [k for (n, k) in state.buttons.queue if k == "repeat"]
    lcdlib.set_repeat(enabled=True)
    release_raw(rig, 32)


def test_get_button_and_inject(rig):
    lcdlib.press("left")
    assert lcdlib.get_button() == "left"
    assert lcdlib.get_button() is None


def test_wait_button(rig):
    state.nav.running += 1      # Skript im fake_sleep aktivieren
    rig.keys(("wait", 30), "right")
    try:
        assert lcdlib.wait_button() == "right"
    finally:
        state.nav.running -= 1


def test_duplicate_pin_error(rig):
    with pytest.raises(LCDError):
        lcdlib.buttons(up=32, down=32, left=25, right=26, ok=27)


def test_active_high_pull_down(rig):
    lcdlib.buttons(up=12, down=13, left=14, right=15, ok=16, pull="down")
    Pin.set_level(16, 1)
    for _ in range(10):
        rig.clock.t += 5
        state.buttons.update()
    assert lcdlib.button_held("ok")
    Pin.set_level(16, 0)
    for _ in range(10):
        rig.clock.t += 5
        state.buttons.update()
    assert lcdlib.button_pressed("ok")


def test_extra_button_and_global_handler(rig):
    lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27, back=14)
    hits = []
    lcdlib.on_button("back", lambda: hits.append(1))
    lcdlib.press("back")
    lcdlib.update()
    assert hits == [1]


def test_buttons_update_api(rig):
    lcdlib.buttons.update()
    lcdlib.set_debounce(50)
    assert state.buttons.debounce_ms == 50
