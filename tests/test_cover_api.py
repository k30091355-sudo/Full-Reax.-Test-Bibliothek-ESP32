# Tests: Top-Level-API von lcdlib (dünne Weiterleitungen und Laufzeit-Einstellungen).
import lcdlib
from lcdlib import state


def test_config_at_runtime(rig):
    lcdlib.print_at(0, 0, "ABC")
    d = lcdlib.config(charset="ascii", backlight=False, cursor=True, blink=True,
                      autoscroll=False)
    assert d["charset"] == "ascii" and d["backlight"] is False
    assert lcdlib.lcd() is state.lcd


def test_button_api_forwarders(rig):
    b = lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27, debounce=30)
    lcdlib.buttons.add("extra", 14)
    assert lcdlib.buttons.manager() is state.buttons
    lcdlib.button_repeat("ok")
    lcdlib.buttons.clear()
    assert b is state.buttons


def test_update_without_navigator(rig):
    nav = state.nav
    state.nav = None
    try:
        lcdlib.update()                        # liest nur Tasten
    finally:
        state.nav = nav


def test_text_forwarders(rig):
    lcdlib.print_wrap("EIN LANGER TEXT DER UMBRICHT", 0)
    lcdlib.clear_area(0, 0, 4)
    assert isinstance(lcdlib.get_cursor(), tuple)
    lcdlib.right_to_left()
    lcdlib.left_to_right()
    lcdlib.write("X")
    lcdlib.flush()


def test_inputs_and_pages(rig):
    rig.keys("down", "down", "ok")             # "<--" = Abbruch
    assert lcdlib.input_password(back=True) is None
    rig.keys("ok")
    assert lcdlib.input_option("WAHL", ["A", "B", "C"], value="B") == "B"
    p = lcdlib.Page("S")
    lcdlib.set_home_page(p)
    lcdlib.refresh_page()
    rig.keys(lcdlib.close_page)
    p.run()
    state.nav.home = None


def test_deinit_backlight_off(rig):
    lcdlib.deinit(backlight_off=True)
    assert state.lcd is None
    lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22, errors="print")
