# Alle Oberflächen auf allen Displaygrößen: nichts darf abstürzen, nichts
# darf über den Rand geschrieben werden, und Eingaben müssen funktionieren.
import pytest

import lcdlib
from lcdlib import state
from lcdlib.input.cursor import CHAR, NEXT

SIZES = [(16, 2), (20, 2), (16, 4), (20, 4), (40, 2), (8, 2)]


def sel(v, kind=CHAR):
    return lambda: state.nav.current().cursor.select(v, kind)


def sized(cols, rows):
    return pytest.mark.lcd(cols, rows)


@pytest.mark.parametrize("cols,rows", SIZES)
def test_all_ui_on_size(cols, rows, rig, request):
    # Fixture-Größe umstellen
    from tools import fake_machine
    fake_machine.reset()
    rig.emu = fake_machine.attach_lcd(cols, rows, 0x27)
    lcdlib.init(cols=cols, rows=rows, errors="raise")
    lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

    # Menü mit vielen Einträgen und Inline-Werten
    m = lcdlib.Menu("HAUPTMENÜ MIT LANGEM TITEL")
    for i in range(12):
        m.add("EINTRAG NUMMER {}".format(i), status="AN" if i % 2 else None)
    m.add_toggle("SCHALTER", True)
    m.add_range("WERT", 5, 0, 10)
    rig.keys("down", "down", "up", "ok")
    assert m.run() == "EINTRAG NUMMER 1"

    rig.keys(sel("M"), "ok", sel("Ä"), "ok", sel(None, NEXT), "ok")
    assert lcdlib.input_text("NAME", max_length=8) == "MÄ"

    rig.keys(sel("4"), "ok", sel("2"), "ok", sel(None, NEXT), "ok")
    assert lcdlib.input_number("ZAHL", min_value=0, max_value=99) == 42

    rig.keys("ok")
    assert lcdlib.confirm("WIRKLICH LÖSCHEN?") is True
    rig.keys("ok")
    lcdlib.message("GESPEICHERT", title="ALLES OK")
    with pytest.raises(lcdlib.LCDError):
        lcdlib.message("X", "FALSCH")
    rig.keys("up", "ok")
    assert lcdlib.counter("ZÄHLER", 1, 0, 9) == 2
    rig.keys("ok")
    lcdlib.toggle("LICHT", False)
    rig.keys("down", "ok")
    lcdlib.selector("FARBE", ["ROT", "GRÜN", "BLAU"])
    lcdlib.progress(66, label="LADEN")
    lcdlib.status([("TEMP", "23°C"), ("WLAN", "OK"), ("AKKU", "80%")])

    f = lcdlib.Form()
    f.add_text("NAME", max_length=4)
    f.add_option("KLASSE", ["5A", "5B"])
    rig.keys(sel("A"), "ok", sel(None, NEXT), "ok", "ok")
    v = f.run()
    assert v["NAME"] == "A" and v["KLASSE"] in ("5A", "5B")

    # nie über den Rand geschrieben: DDRAM außerhalb sichtbarer Bereiche leer
    emu = rig.emu
    visible = set()
    for r in range(rows):
        for c in range(cols):
            visible.add(emu.offsets[r] + c)
    stray = [a for a in range(128) if a not in visible and emu.ddram[a] != 0x20]
    assert stray == [], "Zeichen außerhalb des Displays: {}".format(stray[:5])
