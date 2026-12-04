# Tests: Auswahlmenüs
import pytest

import lcdlib


def make_main(n=6):
    m = lcdlib.Menu("HAUPTMENÜ")
    names = ["EINSTELLUNGEN", "SENSOREN", "SPIELE", "BEENDEN", "INFO", "NETZWERK", "EXTRA", "HILFE"]
    for name in names[:n]:
        m.add(name)
    return m


def test_menu_display_20x4(rig):
    m = make_main(3)
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "ok")
    assert m.run() == "EINSTELLUNGEN"
    s = shots[0]
    assert s[0] == "     HAUPTMENÜ      "
    assert s[1].startswith("→EINSTELLUNGEN")
    assert s[2].startswith(" SENSOREN")
    assert s[3].startswith(" SPIELE")


def test_menu_scrolls_and_keeps_selection_visible(rig):
    m = make_main(6)
    shots = []
    rig.keys("down", "down", "down", lambda: shots.append(rig.screen()), "ok")
    assert m.run() == "BEENDEN"
    s = shots[0]
    assert s[1].startswith(" SENSOREN") and s[1].endswith("↑")
    assert s[3].startswith("→BEENDEN") and s[3].endswith("↓")


def test_menu_wrap_around(rig):
    m = make_main(4)
    rig.keys("up", "ok")
    assert m.run() == "BEENDEN"
    m2 = make_main(4)
    m2.wrap = False
    rig.keys("up", "ok")
    assert m2.run() == "EINSTELLUNGEN"


def test_disabled_items_are_skipped(rig):
    m = make_main(4)
    m.disable("SENSOREN")
    shots = []
    rig.keys("down", lambda: shots.append(rig.screen()), "ok")
    assert m.run() == "SPIELE"
    assert "(SENSOREN)" in shots[0][2]


def test_function_items_and_exit(rig):
    calls = []

    def settings():
        calls.append("settings")

    def quit_():
        calls.append("quit")
        return lcdlib.EXIT

    m = lcdlib.Menu("MENÜ")
    m.add("EINSTELLUNGEN", settings)
    m.add("BEENDEN", quit_)
    rig.keys("ok", "down", "ok")
    m.run()
    assert calls == ["settings", "quit"]


def test_submenu_and_back(rig):
    sub = lcdlib.Menu("EINSTELLUNGEN")
    sub.add("HELLIGKEIT")
    sub.add("LAUTSTÄRKE")
    main = lcdlib.Menu("HAUPTMENÜ")
    main.add("EINSTELLUNGEN", sub)
    main.add("BEENDEN", lambda: lcdlib.EXIT)
    shots = []
    # ins Untermenü, Zurück-Eintrag ansehen, mit ← zurück, dann BEENDEN
    rig.keys("ok", lambda: shots.append(rig.screen()), "down", "down",
             lambda: shots.append(rig.screen()), "left",
             lambda: shots.append(rig.screen()), "down", "ok")
    main.run()
    assert shots[0][0].strip() == "EINSTELLUNGEN"
    assert shots[1][3].startswith("→Zurück")
    assert shots[2][0].strip() == "HAUPTMENÜ"
    assert lcdlib.history()[:2] == ["HAUPTMENÜ", "EINSTELLUNGEN"]


def test_submenu_back_item(rig):
    sub = lcdlib.Menu("SUB")
    sub.add("A")
    main = lcdlib.Menu("MAIN")
    main.add("SUB", sub)
    main.add("ENDE", lambda: lcdlib.EXIT)
    shots = []
    rig.keys("ok", "down", "ok", lambda: shots.append(rig.screen()), "down", "ok")
    main.run()
    assert shots[0][0].strip() == "MAIN"


def test_submenu_value_returns_to_parent_function(rig):
    # Untermenü-Eintrag ohne Funktion schließt das Untermenü
    sub = lcdlib.Menu("FARBE")
    for c in ("ROT", "GRÜN", "BLAU"):
        sub.add(c)
    chosen = []
    main = lcdlib.Menu("MAIN")
    main.add("FARBE", lambda: chosen.append(sub.run()))
    main.add("ENDE", lambda: lcdlib.EXIT)
    rig.keys("ok", "down", "ok", "down", "ok")
    main.run()
    assert chosen == ["GRÜN"]


def test_page_mode(rig):
    m = make_main(8)
    m.set_mode("page")
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "right",
             lambda: shots.append(rig.screen()), "ok")
    pages = []
    m.on_event("page_change", lambda p: pages.append(p))
    assert m.run() == "BEENDEN"
    assert shots[0][0].endswith("1/3")
    assert shots[1][0].endswith("2/3")
    assert shots[1][1].startswith("→BEENDEN")
    assert pages == [1]


def test_status_symbol_and_events(rig):
    on = [True]
    m = lcdlib.Menu("SETUP")
    m.add("LICHT", lambda: on.__setitem__(0, not on[0]), status=lambda: on[0], symbol="heart")
    m.add("ENDE", lambda: lcdlib.EXIT)
    ev = []
    m.on_event("select", lambda it: ev.append(("select", it.name)))
    m.on_event("change", lambda i, it: ev.append(("change", i)))
    m.on_event("enter", lambda menu: ev.append(("enter",)))
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "ok",
             lambda: shots.append(rig.screen()), "down", "ok")
    m.run()
    assert shots[0][1].endswith("AN ") or shots[0][1].rstrip().endswith("AN")
    assert shots[0][1][1] == "♥"
    assert shots[1][1].rstrip().endswith("AUS")
    assert ("enter",) in ev and ("select", "LICHT") in ev and ("change", 1) in ev


def test_dynamic_add_remove_rename(rig):
    m = make_main(3)
    m.add("NEU", at=0)
    m.rename("SPIELE", "GAMES")
    m.remove("SENSOREN")
    assert [i.name for i in m.items] == ["NEU", "EINSTELLUNGEN", "GAMES"]
    m.set_cursor("GAMES")
    m.set_title("TITEL")
    rig.keys("ok")
    assert m.run() == "GAMES"
    m.clear()
    assert m.items == []


@pytest.mark.lcd(16, 2)
def test_menu_on_16x2(rig):
    m = make_main(5)
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "down", "down",
             lambda: shots.append(rig.screen()), "ok")
    assert m.run() == "SPIELE"
    # Titel angegeben -> Überschrift auch auf 16x2
    assert "HAUPTMENÜ" in shots[0][0]
    assert shots[0][1].startswith("→EINSTELLUNGEN")
    assert shots[1][1].startswith("→SPIELE")


@pytest.mark.lcd(16, 2)
def test_menu_without_title_on_16x2(rig):
    m = lcdlib.Menu()
    for n in ("EINS", "ZWEI", "DREI"):
        m.add(n)
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "ok")
    assert m.run() == "EINS"
    assert shots[0][0].startswith("→EINS")
    assert shots[0][1].startswith(" ZWEI")


def test_menu_title_only_when_given(rig):
    for title, first in (("HAUPTMENÜ", "HAUPTMENÜ"), ("", "→A")):
        m = lcdlib.Menu(title)
        m.add("A")
        m.add("B")
        shots = []
        rig.keys(lambda: shots.append(rig.screen()), "ok")
        m.run()
        assert first in shots[0][0]


def test_block_cursor_style(rig):
    m = make_main(3)
    m.cursor_style = "block"
    seen = []
    rig.keys("down", lambda: seen.append((rig.emu.blink, rig.emu.cursor_pos())), "ok")
    m.run()
    assert seen[0] == (True, (0, 2))


def test_menu_refresh_ms(rig):
    count = [0]

    def status():
        count[0] += 1
        return str(count[0])
    m = lcdlib.Menu("LIVE", refresh_ms=100)
    m.add("WERT", None, status=status)
    rig.keys(("wait", 1000), "ok")
    m.run()
    assert count[0] >= 5


def test_input_option(rig):
    rig.keys("down", "down", "ok")
    assert lcdlib.input_option("FARBE", ["ROT", "GRÜN", "BLAU"]) == "BLAU"


def test_start_requires_home(rig):
    from lcdlib.core.errors import LCDError
    with pytest.raises(LCDError):
        lcdlib.start()


def test_display_cleared_after_run(rig):
    m = make_main(2)
    rig.keys("ok")
    m.run()
    assert all(l.strip() == "" for l in rig.screen())
    lcdlib.print("NORMAL WEITER")
    assert rig.screen()[0].startswith("NORMAL WEITER")


def test_untermenue_ohne_zurueck(rig):
    shots = []
    gewaehlt = []

    def anzahl():
        m = lcdlib.Menu("Wähle deine Anzahl!", ZURÜCK=False)
        m.add("1 Versuch", value=1)
        m.add("3 Versuche", value=3)
        gewaehlt.append(m.run())

    haupt = lcdlib.Menu("HAUPTMENÜ")
    haupt.add("Trainieren", anzahl)
    haupt.add("Ende")
    rig.keys("ok", "down", "down", lambda: shots.append(rig.screen()),
             "left",                               # ← geht hier NICHT zurück
             "ok", "down", "ok")
    assert haupt.run() == "Ende"
    assert gewaehlt == [1]                         # wrap: 2x ↓ wieder beim ersten
    assert "Zurück" not in "".join(shots[0])


def test_zurueck_schreibweise_und_eigener_text(rig):
    shots = []
    unter = lcdlib.Menu("UNTER")
    unter.add("A")
    eigen = lcdlib.Menu("EIGEN", Zurück="Abbrechen")
    eigen.add("B")
    haupt = lcdlib.Menu("HAUPT")
    haupt.add("Unter", unter)
    haupt.add("Eigen", eigen)
    haupt.add("Ende")
    snap = lambda: shots.append(rig.screen())
    rig.keys("ok", snap, "left", "down", "ok", snap, "left", "down", "ok")
    assert haupt.run() == "Ende"
    assert shots[0][2].startswith(" Zurück")
    assert shots[1][2].startswith(" Abbrechen")
    with pytest.raises(TypeError):
        lcdlib.Menu("X", zurueck=False)
