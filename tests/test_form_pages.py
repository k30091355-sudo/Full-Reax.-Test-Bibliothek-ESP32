# Tests: Formulare, Seiten/Navigation
import pytest

import lcdlib
from lcdlib import state
from lcdlib.input.cursor import CHAR, NEXT, PREV, DELETE


def sel(v, kind=CHAR):
    return lambda: state.nav.current().cursor.select(v, kind)


def test_form_text_number_option(rig):
    form = lcdlib.Form("ANMELDUNG")
    form.add_text("NAME", max_length=12)
    form.add_number("ALTER", min_value=1, max_value=99)
    form.add_option("FARBE", ["ROT", "GRÜN", "BLAU"])
    rig.keys(sel("M"), "ok", sel("A"), "ok", sel("X"), "ok", sel(None, NEXT), "ok",
             sel("1"), "ok", sel("2"), "ok", sel(None, NEXT), "ok",
             "down", "ok")
    assert form.run() == {"NAME": "MAX", "ALTER": 12, "FARBE": "GRÜN"}


def test_form_back_arrow_goes_to_previous_step_and_keeps_value(rig):
    form = lcdlib.Form()
    form.add_text("NAME")
    form.add_number("ALTER")
    shots = []
    rig.keys(sel("O"), "ok", sel(None, NEXT), "ok",
             sel(None, PREV), "ok",                       # zurück zu NAME
             lambda: shots.append(rig.screen()[0]),
             sel("H"), "ok", sel(None, NEXT), "ok",
             sel("5"), "ok", sel(None, NEXT), "ok")
    assert form.run() == {"NAME": "OH", "ALTER": 5}
    assert shots[0].startswith("NAME:O_")


def test_form_first_step_has_no_back(rig):
    form = lcdlib.Form()
    form.add_option("G", ["A", "B"])
    form.add_text("NAME")
    rig.keys("left", "down", "ok",                     # ← tut im 1. Schritt nichts
             sel("X"), "ok", sel(None, NEXT), "ok")
    assert form.run() == {"G": "B", "NAME": "X"}
    form2 = lcdlib.Form()
    form2.add_text("NAME")
    shots2 = []
    rig.keys(lambda: shots2.append(rig.screen()), sel("A"), "ok", sel(None, NEXT), "ok")
    assert form2.run() == {"NAME": "A"}
    assert "<--" not in shots2[0][3]


def test_form_back_resets_value(rig):
    form = lcdlib.Form()
    form.add_text("NAME")
    form.add_number("ALTER")
    shots = []
    rig.keys(sel("M"), "ok", sel(None, NEXT), "ok",           # NAME = M
             sel("1"), "ok", sel(None, PREV), "ok",           # ALTER 1, dann <--
             lambda: shots.append(rig.screen()[0]),
             sel(None, NEXT), "ok",
             lambda: shots.append(rig.screen()[0]),
             sel("2"), "ok", sel(None, NEXT), "ok")
    assert form.run() == {"NAME": "M", "ALTER": 2}
    assert shots[0].startswith("NAME:M_")                    # zurück beim Namen
    assert shots[1].startswith("ALTER:_")                    # Alter wurde zurückgesetzt


def test_form_option_left_goes_back(rig):
    form = lcdlib.Form()
    form.add_number("N")
    form.add_option("O", ["A", "B"])
    rig.keys(sel("1"), "ok", sel(None, NEXT), "ok", "left",
             sel(None, DELETE), "ok", sel("2"), "ok", sel(None, NEXT), "ok", "ok")
    assert form.run() == {"N": 2, "O": "A"}


def test_form_skip_if_yes_no_pin_and_confirm(rig):
    form = lcdlib.Form(confirm=True)
    form.add_yes_no("WLAN", default=False)
    form.add_text("SSID", skip_if=lambda v: not v.get("WLAN"))
    form.add_pin("PIN", 4)
    shots = []
    rig.keys("ok",                                         # NEIN behalten
             sel("1"), "ok", sel("2"), "ok", sel("3"), "ok", sel("4"), "ok",
             sel(None, NEXT), "ok",
             lambda: shots.append(rig.screen()), "ok")      # Bestätigung: JA
    res = form.run()
    assert res == {"WLAN": False, "PIN": "1234"}
    assert shots[0][0].startswith("SPEICHERN?")
    assert "PIN: ****" in "\n".join(shots[0])
    form.reset()
    assert form.values == {}


def test_form_confirm_no_returns_to_last_field(rig):
    form = lcdlib.Form(confirm=True)
    form.add_number("N")
    rig.keys(sel("1"), "ok", sel(None, NEXT), "ok",
             "right", "ok",                                  # NEIN
             sel("2"), "ok", sel(None, NEXT), "ok", "ok")
    assert form.run() == {"N": 12}


# ---------------------------------------------------------------- Seiten
def test_page_with_draw_function_and_back(rig):
    def show_temperature(lcd):
        lcdlib.print("TEMPERATUR:")
        lcdlib.print_at(0, 2, "23 GRAD")
    page = lcdlib.Page("SENSOREN", draw=show_temperature)
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "left")
    lcdlib.open_page(page)
    assert shots[0][0].strip() == "SENSOREN"
    assert shots[0][1].startswith("TEMPERATUR:")
    assert shots[0][2].startswith("23 GRAD")


def test_page_handlers_and_live_text(rig):
    count = [0]
    page = lcdlib.Page("ZÄHLER")
    page.add_text(0, 1, lambda: "WERT: {}".format(count[0]))
    page.on("up", lambda: count.__setitem__(0, count[0] + 1))
    page.on("ok", lambda: lcdlib.EXIT)
    shots = []
    rig.keys("up", "up", lambda: shots.append(rig.screen()[1]), "ok")
    page.run()
    assert shots[0].startswith("WERT: 2")


def test_menu_opens_page_and_back_returns(rig):
    info = lcdlib.Page("INFO", lines=["VERSION 1.0"])
    m = lcdlib.Menu("MAIN")
    m.add("INFO", info)
    m.add("ENDE", lambda: lcdlib.EXIT)
    shots = []
    rig.keys("ok", lambda: shots.append(rig.screen()), "left",
             lambda: shots.append(rig.screen()), "down", "ok")
    m.run()
    assert shots[0][1].startswith("VERSION 1.0")
    assert shots[1][0].strip() == "MAIN"


def test_open_page_inside_running_program_and_back(rig):
    p2 = lcdlib.Page("SEITE 2")
    p1 = lcdlib.Page("SEITE 1")
    p1.on("right", lambda: lcdlib.open_page(p2))
    p1.on("ok", lambda: lcdlib.EXIT)
    shots = []
    rig.keys("right", lambda: shots.append(lcdlib.get_current_page().title),
             lambda: lcdlib.back(), lambda: shots.append(rig.screen()[0].strip()), "ok")
    p1.run()
    assert shots == ["SEITE 2", "SEITE 1"]


def test_next_and_previous_page(rig):
    a = lcdlib.Page("A")
    b = lcdlib.Page("B")
    c = lcdlib.Page("C")
    lcdlib.set_pages([a, b, c])
    for p in (a, b, c):
        p.on("right", lcdlib.next_page)
        p.on("left", lcdlib.previous_page)
        p.on("ok", lambda: lcdlib.EXIT)
    seen = []
    look = lambda: seen.append(rig.screen()[0].strip())
    rig.keys("right", look, "right", look, "right", look, "left", look, "ok")
    lcdlib.open_page(a)
    assert seen == ["B", "C", "A", "C"]


def test_page_refresh_ms(rig):
    n = [0]

    def draw(lcd):
        n[0] += 1
    page = lcdlib.Page("LIVE", draw=draw, refresh_ms=200)
    rig.keys(("wait", 1100), "left")
    page.run()
    assert n[0] >= 5


def test_go_home_and_start(rig):
    home = lcdlib.Menu("HOME")
    sub = lcdlib.Menu("SUB")
    sub.add("HEIM", lcdlib.go_home)
    home.add("SUB", sub)

    class Stop(Exception):
        pass

    def stop():
        raise Stop()
    home.add("STOP", stop)
    shots = []
    rig.keys("ok", "ok", lambda: shots.append(rig.screen()[0].strip()), "down", "ok")
    with pytest.raises(Stop):
        lcdlib.start(home)
    assert shots == ["HOME"]


def test_update_non_blocking_loop(rig):
    hits = []
    lcdlib.on_button("ok", lambda: hits.append("ok"))
    lcdlib.press("ok")
    lcdlib.update()
    assert hits == ["ok"]


def test_custom_screen_class(rig):
    class Counter(lcdlib.Screen):
        def __init__(self):
            lcdlib.Screen.__init__(self)
            self.n = 0

        def draw(self, lcd):
            lcd.renderer.text(0, 0, "N={}".format(self.n))

        def handle(self, name, kind):
            if name == "up":
                self.n += 1
                return True
            if name == "ok":
                self.close(self.n)
            return False
    rig.keys("up", "up", "up", "ok")
    assert lcdlib.run(Counter()) == 3


def test_page_registry_is_bounded(rig):
    from lcdlib.menus.pages import Page
    for i in range(100):
        lcdlib.Page("P{}".format(i))
    assert len(Page._all) <= Page.MAX_AUTO


def test_form_skipped_field_has_no_stale_value(rig):
    from lcdlib.input.cursor import CHAR, NEXT

    def sel(v, kind=CHAR):
        return lambda: lcdlib.state.nav.current().cursor.select(v, kind)
    f = lcdlib.Form()
    f.add_yes_no("FIRMA", default=True)
    f.add_text("FIRMENNAME", max_length=5, skip_if=lambda v: not v.get("FIRMA"))
    rig.keys("ok", sel("X"), "ok", sel(None, NEXT), "ok")
    assert f.run() == {"FIRMA": True, "FIRMENNAME": "X"}
    rig.keys("down", "ok")                       # jetzt NEIN -> Feld übersprungen
    assert f.run() == {"FIRMA": False}


@pytest.mark.lcd(16, 2)
def test_confirm_summary_on_two_rows(rig):
    seen = []
    f = lcdlib.Form(confirm=True)
    f.add_option("KLASSE", ["5A", "5B"])
    f.add_yes_no("NEWS")
    rig.keys("ok", "ok", lambda: seen.append(rig.screen()[0]), "down",
             lambda: seen.append(rig.screen()[0]), "down",
             lambda: seen.append(rig.screen()[0]), "ok")
    assert f.run() == {"KLASSE": "5A", "NEWS": True}
    assert seen[0].startswith("SPEICHERN?") and seen[0].endswith("↓")
    assert seen[1].startswith("KLASSE: 5A")
    assert seen[2].startswith("NEWS: JA") and seen[2].endswith("↑")


def test_confirm_summary_scroll_marks(rig):
    seen = []
    f = lcdlib.Form(confirm=True)
    for n in ("A", "B", "C"):
        f.add_yes_no(n)
    rig.keys("ok", "ok", "ok", lambda: seen.append(rig.screen()), "down",
             lambda: seen.append(rig.screen()), "ok")
    f.run()
    assert seen[0][2].endswith("↓") and not seen[0][1].endswith("↑")
    assert seen[1][1].endswith("↑") and seen[1][2].startswith("C: JA")
