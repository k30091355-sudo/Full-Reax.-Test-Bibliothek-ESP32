# Tests: seltenere Wege durch Menu (Fehlermeldungen, Sonderfälle).
import lcdlib
from lcdlib import state


def test_menu_items_in_constructor_and_lookup(rig):
    m = lcdlib.Menu("M", items=[("A", None), "B", ["C"]])
    assert [i.name for i in m.items] == ["A", "B", "C"]
    assert m._find(1) == 1 and m._find(9) == -1 and m._find("X") == -1
    assert m.remove("X") is False
    assert m.rename("X", "Y") is False
    m.set_status("B", "ok")
    m.set_symbol("B", "heart")
    m.set_status("X", "ok")         # unbekannt: still ignoriert
    assert m.get("B").status == "ok" and m.get("B").symbol == "heart"
    assert m.set_mode("quer") is False
    assert m.set_cursor("NIX") is False
    m.index = 2
    m.remove(2)
    assert m.index == 1
    assert m.pages() >= 1


def test_menu_value_errors_and_clamping(rig):
    m = lcdlib.Menu("M")
    r = m.add_range("Z", value=-5, min_value=0, max_value=10)
    assert r.data == 0
    r2 = m.add_range("Y", value=50, min_value=0, max_value=10, wrap=True)
    assert r2.data == 10
    r2.step_value(1)
    assert r2.data == 0             # wrap über das Maximum
    r2.step_value(-1)
    assert r2.data == 10            # wrap unter das Minimum
    m.add("NORMAL")
    assert m.set_value("NORMAL", 1) is False
    assert m.set_value("Z", 7) is True and m.get_value("Z") == 7
    assert m.get("NORMAL").value_text() == ""


def test_menu_status_function_error(rig, capsys):
    m = lcdlib.Menu("M")

    def bad():
        raise ValueError("kaputt")
    m.add("A", status=bad)
    rig.keys("ok")
    m.run()
    assert "Menüstatus-Fehler" in capsys.readouterr().out


def test_menu_empty_and_no_title_and_center(rig):
    m = lcdlib.Menu("")
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "ok", "right", "left")
    m.exit_on_left = True
    m.run()
    assert "(LEER)" in shots[0][0]
    m2 = lcdlib.Menu("T", align="center", cursor="custom:*")
    m2.add("A", symbol=0x7E)
    m2.add("B", symbol="#")
    m2.add("C", symbol="heart")
    rig.keys(lambda: shots.append(rig.screen()), "ok")
    assert m2.run() == "A"
    assert "*" in shots[-1][1]


def test_menu_page_mode_left_right(rig):
    m = lcdlib.Menu("P", mode="page")
    for i in range(8):
        m.add("E{}".format(i))
    m.disable("E3")
    seen = []
    m.on_event("page_change", lambda p: seen.append(p))
    rig.keys("right", "left", "left", "down", "down", "down", "ok")
    res = m.run()
    assert res.startswith("E")
    one = lcdlib.Menu("P", mode="page")
    one.add("A")
    assert one._page_step(1) is False


def test_menu_page_change_event_via_move(rig):
    m = lcdlib.Menu("P", mode="page")
    for i in range(5):
        m.add("E{}".format(i))
    seen = []
    m.on_event("page_change", lambda p: seen.append(p))
    rig.keys("down", "down", "down", "ok")
    m.run()
    assert seen


def test_menu_range_ok_opens_counter_and_on_change(rig):
    got = []
    m = lcdlib.Menu("M")
    m.add_range("Z", value=1, min_value=0, max_value=9, on_change=got.append)
    m.add("ENDE")
    rig.keys("ok", "up", "ok", "down", "ok")
    assert m.run() == "ENDE"
    assert got == [2]


def test_menu_select_disabled_and_unknown_target(rig):
    m = lcdlib.Menu("M")
    m.add("A", enabled=False)
    m.add("B", target=42)          # weder Funktion noch Screen
    assert m.select() is False
    m.index = 1
    m.nav = state_nav()
    assert m.select() is False
    assert lcdlib.Menu("L").select() is False


def state_nav():
    from lcdlib import state
    return state.require_nav()


def test_menu_function_returns_screen_and_open_back(rig):
    sub = lcdlib.Menu("SUB")
    sub.add("X", lambda: sub.back())
    m = lcdlib.Menu("M")
    m.add("A", lambda: sub)
    m.add("ENDE")
    rig.keys("ok", "ok", "down", "ok")
    assert m.run() == "ENDE"


def test_menu_open_inside_running_and_standalone(rig):
    sub = lcdlib.Menu("SUB")
    sub.add("Y")
    m = lcdlib.Menu("M")
    m.add("A", lambda: sub.open(), stay=True)
    m.add("ENDE")
    rig.keys("ok", "left", "down", "ok")
    assert m.run() == "ENDE"
    rig.keys("ok")
    assert sub.open() == "Y"


def test_menu_reopen_with_bad_index_and_disabled_first(rig):
    m = lcdlib.Menu("M")
    m.add("A", enabled=False)
    m.add("B")
    m.index = 9
    rig.keys("ok")
    assert m.run() == "B"


def test_menu_right_long_press_does_nothing(rig):
    m = lcdlib.Menu("M")
    m.add("A")
    assert m.handle("right", "repeat") is False
    assert m.handle("ok", "release") is False
    m.top = 3
    m.index = 0
    rig.keys("ok")
    assert m.run() == "A"


def test_menu_without_title_uses_first_line(rig):
    m = lcdlib.Menu("HAUPTMENÜ", show_title=False)
    for n in ("LICHT", "TON", "UHR", "WLAN", "INFO"):
        m.add(n, lambda: None)
    state.nav.open(m)
    lcdlib.update()
    assert rig.screen()[0].startswith("→LICHT")
    assert rig.screen()[3].startswith(" WLAN")
    m.set_show_title(True)
    lcdlib.update()
    assert "HAUPTMENÜ" in rig.screen()[0]
    assert rig.screen()[1].startswith("→LICHT")
    m.set_show_title(None)
    assert m.show_title is None
