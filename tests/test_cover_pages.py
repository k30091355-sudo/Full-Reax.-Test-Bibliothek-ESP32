# Tests: Seiten-Funktionen (seltenere Wege).
from lcdlib import state
from lcdlib.menus import pages as P


def test_page_text_error_hooks_and_close_page(rig, capsys):
    calls = []

    def bad():
        raise ValueError("x")
    p = P.Page("T", on_open=lambda: calls.append("open"), on_close=lambda: calls.append("close"))
    p.add_text(0, 1, bad)
    p.add_text(0, 2, "fest")
    p.set_title("NEU")
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "up",
             lambda: (p.clear_texts(), P.refresh_page()), P.close_page)
    p.run()
    assert calls == ["open", "close"]
    assert "FEHLER" in shots[0][1] and "NEU" in shots[0][0]
    assert "Seiten-Text-Fehler" in capsys.readouterr().out


def test_go_home_without_home_and_set_home(rig):
    a = P.Page("A")
    b = P.Page("B")
    seen = []

    def at_a():
        P.open_page(b)

    def at_b():
        seen.append(P.get_current_page().title)
        P.go_home()                          # keine Startseite: alles über A zu
    rig.keys(at_a, at_b, lambda: seen.append(P.get_current_page().title), "left")
    a.run()
    assert seen == ["B", "A"]
    P.set_home_page(a)
    assert state.nav.home is a
    state.nav.home = None


def test_next_page_standalone_and_no_pages(rig):
    nav = state.require_nav()
    old = P.Page._all[:]
    P.Page._all[:] = []
    nav.pages = None
    assert P.next_page() is None
    P.Page("X")
    rig.keys("left")
    P.next_page()                            # startet die Seite selbst
    P.Page._all[:] = old
