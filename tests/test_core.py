# Tests: LCD-Treiber, Grundbefehle, Zeichensatz, Renderer, Fehler
import pytest

import lcdlib
from lcdlib import state
from lcdlib.core import glyphs
from lcdlib.core.errors import LCDError
from tools import fake_machine


def test_init_and_print(rig):
    lcdlib.clear()
    lcdlib.print("Hallo Welt!")
    lcdlib.set_cursor(0, 1)
    lcdlib.print("ESP32 funktioniert")
    s = rig.screen()
    assert s[0].startswith("Hallo Welt!")
    assert s[1] == "ESP32 funktioniert  "
    assert rig.emu.backlight and rig.emu.display


def test_print_at_coordinates_x_is_column(rig):
    lcdlib.print_at(5, 2, "ESP32")
    assert rig.screen()[2] == "     ESP32          "


def test_umlauts_and_symbols(rig):
    lcdlib.print_at(0, 0, "ÄÖÜ äöüß 23°C")
    assert rig.screen()[0].startswith("ÄÖÜ äöüß 23°C")
    # große Umlaute sind eigene Zeichen (Plätze 0..7)
    assert rig.emu.codes(0)[0] < 8


def test_only_changed_chars_are_sent(rig):
    lcdlib.print_at(0, 0, "TEMP: 21.5")
    before = rig.emu.data_writes
    lcdlib.print_at(0, 0, "TEMP: 21.6")
    assert rig.emu.data_writes - before == 1


def test_print_number_and_lines(rig):
    lcdlib.print_number(3.14159, 2, 0, 0)
    lcdlib.print_center(1, "MITTE")
    lcdlib.print_right(2, "RECHTS")
    s = rig.screen()
    assert s[0].startswith("3.14")
    assert s[1] == "       MITTE        "
    assert s[2] == "              RECHTS"


def test_overflow_modes(rig):
    lcdlib.print_at(0, 0, "DIESER TEXT IST ZU LANG FÜR DAS LCD")
    assert rig.screen()[0] == "DIESER TEXT IST ZU L"
    lcdlib.clear()
    lcdlib.config(overflow="wrap")
    lcdlib.print_at(0, 0, "DIESER TEXT IST ZU LANG")
    assert rig.screen()[1].startswith("ANG")
    lcdlib.clear()
    lcdlib.config(overflow="error")
    assert lcdlib.print_at(0, 0, "DIESER TEXT IST ZU LANG") is False
    assert rig.screen()[0].strip() == ""


def test_position_error_message(rig, capsys):
    assert lcdlib.print_at(21, 0, "x") is False
    out = capsys.readouterr().out
    assert "LCD ERROR" in out and "X=21" in out


def test_error_mode_raise(rig):
    lcdlib.config(errors="raise")
    with pytest.raises(LCDError):
        lcdlib.set_cursor(0, 9)
    lcdlib.config(errors="print")


def test_wrong_address():
    fake_machine.reset()
    fake_machine.attach_lcd(20, 4, 0x27)
    with pytest.raises(LCDError) as e:
        lcdlib.init(address=0x30)
    assert "0x30 nicht gefunden" in str(e.value)
    assert "0x27" in str(e.value)


def test_invalid_size():
    fake_machine.reset()
    fake_machine.attach_lcd(20, 4, 0x27)
    with pytest.raises(LCDError):
        lcdlib.init(cols=21, rows=3)


def test_auto_address_and_scan(rig, capsys):
    fake_machine.reset()
    emu = fake_machine.attach_lcd(16, 2, 0x3F)
    lcdlib.init(cols=16, rows=2, address=None)
    assert lcdlib.get_address() == 0x3F
    assert lcdlib.get_size() == (16, 2) and lcdlib.width() == 16 and lcdlib.height() == 2
    found = lcdlib.scan_i2c()
    assert found == [0x3F]
    assert "0x3F" in capsys.readouterr().out
    lcdlib.print("16x2 OK")
    assert emu.screen_text()[0].startswith("16x2 OK")


def test_reinit_twice(rig):
    lcdlib.init(cols=20, rows=4)
    lcdlib.init(cols=20, rows=4)
    lcdlib.print("NOCHMAL")
    assert rig.screen()[0].startswith("NOCHMAL")


def test_display_backlight_cursor(rig):
    lcdlib.backlight_off()
    assert not rig.emu.backlight
    lcdlib.backlight_on()
    assert rig.emu.backlight
    lcdlib.display_off()
    assert not rig.emu.display
    lcdlib.display_on()
    assert rig.emu.display
    lcdlib.set_cursor(3, 1)
    lcdlib.cursor_on()
    assert rig.emu.cursor and rig.emu.cursor_pos() == (3, 1)
    lcdlib.cursor_blink(True)
    assert rig.emu.blink
    lcdlib.cursor_off()
    assert not rig.emu.cursor and not rig.emu.blink


def test_scroll_and_home(rig):
    lcdlib.scroll_left(2)
    assert rig.emu.shift == -2
    lcdlib.scroll_right()
    assert rig.emu.shift == -1


def test_create_char_and_write_char(rig):
    heart = [0, 0b01010, 0b11111, 0b11111, 0b01110, 0b00100, 0, 0]
    assert lcdlib.create_char(7, heart)
    lcdlib.write_char(7, 0, 0)
    assert rig.emu.codes(0)[0] == 7
    assert rig.emu.glyph(7) == bytes(heart)
    # automatische Vergabe nutzt den reservierten Platz nicht
    lcdlib.print_at(2, 0, "ÄÖÜ")
    assert 7 not in rig.emu.codes(0)[2:5]
    assert lcdlib.create_char(9, heart) is False


def test_slot_overflow_uses_fallback(rig):
    # mehr als 8 verschiedene eigene Zeichen gleichzeitig
    names = ["Ä", "Ö", "Ü", "heart", "bell", "lock", "check", "wifi", "thermo", "bat2"]
    for i, n in enumerate(names):
        lcdlib.write_glyph(n, i, 0)
    codes = rig.emu.codes(0)
    custom = [c for c in codes[:10] if c < 8]
    assert len(custom) == 8          # 8 Plätze belegt
    assert len(set(custom)) == 8     # alle verschieden
    # nach dem Entfernen werden Plätze wieder frei
    lcdlib.clear()
    lcdlib.write_glyph("heart", 0, 1)
    assert rig.emu.glyph(rig.emu.codes(1)[0]) == glyphs.get("heart")


def test_charset_modes(rig):
    lcdlib.set_charset("ROM")
    lcdlib.print_at(0, 0, "Ä")
    assert rig.emu.codes(0)[0] == 0xE1
    lcdlib.set_charset("ASCII")
    lcdlib.print_at(0, 0, "Äß")
    assert rig.emu.codes(0)[:2] == b"As"
    lcdlib.set_charset("GERMAN")
    lcdlib.map_char("€", 0x45)
    lcdlib.print_at(0, 1, "€")
    assert rig.emu.codes(1)[0] == 0x45
    lcdlib.print_at(0, 2, "a\\b~")
    assert rig.screen()[2].startswith("a\\b~")


def test_arrows_heart_check_in_text(rig):
    # ↑ ↓ ♥ ✓ gibt es nicht im LCD-ROM: werden eigene Zeichen (wie Ä Ö Ü)
    lcdlib.print_at(0, 0, "↑Essen ↓Bett ♥ ✓ ←→")
    assert rig.screen()[0].startswith("↑Essen ↓Bett ♥ ✓ ")
    assert rig.emu.codes(0)[0] < 8 and rig.emu.codes(0)[7] < 8
    assert rig.emu.codes(0)[17:19] == bytes([0x7F, 0x7E])     # ← → aus dem ROM
    lcdlib.set_charset("ROM")
    lcdlib.print_at(0, 1, "↑↓♥✓")
    assert rig.emu.codes(1)[:4] == b"^v*+"
    lcdlib.set_charset("ASCII")
    lcdlib.print_at(0, 2, "↑↓")
    assert rig.emu.codes(2)[:2] == b"^v"
    lcdlib.set_charset("GERMAN")


def test_raw_command_and_redraw(rig):
    lcdlib.print_at(0, 0, "HALLO")
    lcdlib.command(0x01)            # direktes Löschen am Puffer vorbei
    assert rig.screen()[0].strip() == ""
    lcdlib.redraw()
    assert rig.screen()[0].startswith("HALLO")


def test_hold_release_batches(rig):
    lcdlib.hold()
    lcdlib.print_at(0, 0, "A")
    lcdlib.print_at(0, 1, "B")
    assert rig.screen()[0][0] == " "
    lcdlib.release()
    assert rig.screen()[0][0] == "A" and rig.screen()[1][0] == "B"


def test_16x4_offsets():
    fake_machine.reset()
    emu = fake_machine.attach_lcd(16, 4, 0x27)
    lcdlib.init(cols=16, rows=4)
    lcdlib.print_at(0, 3, "ZEILE 4")
    assert emu.screen_text()[3].startswith("ZEILE 4")


def test_print_multiple_values_and_newline(rig):
    lcdlib.print("TEMP", 21, "C")
    assert rig.screen()[0].startswith("TEMP 21 C")
    lcdlib.clear()
    lcdlib.print("ZEILE1\nZEILE2")
    assert rig.screen()[1].startswith("ZEILE2")


def test_raw_autoscroll_mode(rig):
    lcdlib.set_cursor(10, 0)
    lcdlib.autoscroll(True)
    lcdlib.print("AB")
    assert rig.emu.entry_shift
    lcdlib.autoscroll(False)
    assert not rig.emu.entry_shift


def test_not_initialized_error():
    lcdlib.deinit()
    state.lcd = None
    with pytest.raises(LCDError):
        lcdlib.print("x")


def test_newline_in_error_overflow_mode(rig):
    lcdlib.config(overflow="error", errors="raise")
    lcdlib.clear()
    lcdlib.print("AB\nCD")
    s = rig.screen()
    assert s[0].startswith("AB ") and s[1].startswith("CD ")
    with pytest.raises(lcdlib.LCDError):
        lcdlib.print_at(0, 3, "X\nY")
    with pytest.raises(lcdlib.LCDError):
        lcdlib.print_at(0, 0, "A" * 10 + "\n" + "B" * 30)
    lcdlib.config(overflow="cut", errors="print")


def test_lcderror_micropython_kompatibel():
    # MicroPython kennt kein Exception.__init__ -> nur super().__init__ benutzen
    import os
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lcdlib")
    for d, _, files in os.walk(root):
        for f in files:
            if f.endswith(".py"):
                assert "Exception.__init__" not in open(os.path.join(d, f), encoding="utf-8").read(), f
    from lcdlib.core.errors import LCDError
    e = LCDError("TEST")
    assert str(e) == "LCD ERROR: TEST" and e.message == "TEST"
