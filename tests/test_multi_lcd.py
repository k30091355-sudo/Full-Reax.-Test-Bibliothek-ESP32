# Tests: mehrere LCDs (init + add_lcd + use) und Info-Seite mit einem Knopf
import pytest

import lcdlib
from lcdlib import state
from lcdlib.core.lcd import LCDError
from tools import fake_machine


def _second(rig, cols=16, rows=2, address=0x26):
    return fake_machine.attach_lcd(cols, rows, address, add=True)


def test_add_lcd_same_bus(rig):
    emu2 = _second(rig)
    first = state.lcd
    lcd2 = lcdlib.add_lcd(16, 2, address=0x26)
    assert lcd2.i2c is first.i2c                 # selber Bus
    assert state.lcd is first                    # erstes bleibt aktiv
    assert lcdlib.get_lcds() == [first, lcd2]
    lcd2.print_at(0, 0, "ZWEI")
    lcdlib.print_at(0, 0, "EINS")
    assert emu2.screen_text(rig.gmap)[0].startswith("ZWEI")
    assert rig.screen()[0].startswith("EINS")


def test_add_lcd_auto_address(rig):
    _second(rig, address=0x3F)
    lcd2 = lcdlib.add_lcd(16, 2)
    assert lcd2.address == 0x3F


def test_add_lcd_errors(rig):
    with pytest.raises(LCDError):
        lcdlib.add_lcd(16, 2, address=0x27)      # Adresse schon belegt
    with pytest.raises(LCDError):
        lcdlib.add_lcd(16, 2)                    # kein weiteres LCD am Bus
    with pytest.raises(LCDError):
        lcdlib.add_lcd(16, 2, sda=18)            # scl fehlt


def test_add_lcd_other_pins(rig):
    _second(rig)
    lcd2 = lcdlib.add_lcd(16, 2, address=0x26, sda=18, scl=19)
    assert lcd2.i2c is not state.lcd.i2c


def test_use_switches_menus_and_messages(rig):
    emu2 = _second(rig)
    lcd1 = state.lcd
    lcd2 = lcdlib.add_lcd(16, 2, address=0x26)
    assert lcdlib.use(lcd2) is lcd1
    assert state.lcd is lcd2 and state.nav is lcd2.nav
    shots = []
    rig.keys(lambda: shots.append(emu2.screen_text(rig.gmap)), "down", "ok")
    m = lcdlib.Menu()
    m.add("ROT")
    m.add("BLAU")
    assert m.run() == "BLAU"
    assert "ROT" in shots[0][0]
    lcdlib.use(1)                                # Nummer geht auch
    assert state.lcd is lcd1
    lcdlib.print_at(0, 0, "Zurück AUF 1")
    assert rig.screen()[0].startswith("Zurück AUF 1")
    with pytest.raises(LCDError):
        lcdlib.use(3)


def test_deinit_all(rig):
    emu2 = _second(rig)
    lcd2 = lcdlib.add_lcd(16, 2, address=0x26)
    lcd2.print_at(0, 0, "X")
    lcdlib.deinit()
    assert state.lcd is None and state.lcds == []
    assert emu2.screen_text(rig.gmap)[0].strip() == ""
    lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)   # für Fixture-Ende


def test_info_single_button(rig):
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "down", "left", "ok")
    assert lcdlib.info("Bist du bereit zum Starten?", button="JA") is True
    assert shots[0][0].startswith("Bist du bereit zum")
    assert shots[0][1].startswith("Starten?")
    assert shots[0][2].startswith("→ JA")
    assert "NEIN" not in "".join(shots[0])


def test_confirm_no_none(rig):
    rig.keys("ok")
    assert lcdlib.confirm("WEITER?", yes="OK", no=None) is True


@pytest.mark.lcd(16, 2)
def test_info_16x2_scrolls(rig):
    shots = []
    snap = lambda: shots.append(rig.screen())
    rig.keys(snap, "down", snap, "ok")
    assert lcdlib.info("Bist du bereit zum Starten der Messung?") is True
    assert "WEITER" in shots[0][1]
    assert shots[0][0] != shots[1][0]            # Text ist weitergerollt


def test_info_zentriert_mit_variable(rig):
    shots = []
    zeit = 253
    rig.keys(lambda: shots.append(rig.screen()), "ok")
    assert lcdlib.info("Deine Zeit:\n{} ms".format(zeit), center=True) is True
    s = shots[0]
    assert s[0] == "    Deine Zeit:     "
    assert s[1] == "       253 ms       "
    assert s[2] == "      → WEITER      "


@pytest.mark.lcd(16, 2)
def test_info_zentriert_16x2(rig):
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "ok")
    lcdlib.info("Zeit: 253 ms", center=True)
    assert shots[0][0] == "  Zeit: 253 ms  "
    assert shots[0][1].strip() == "→ WEITER"


def test_confirm_zentriert(rig):
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "ok")
    assert lcdlib.confirm("NOCHMAL?", center=True) is True
    assert shots[0][0] == "      NOCHMAL?      "
    assert shots[0][1].startswith("→ JA")
