# Tests: Inline-Werte im Menü, Energiesparmodus, Adafruit-Kompatibilität
import pytest

import lcdlib
from lcdlib.core.errors import LCDError
from tools import fake_machine


def build():
    m = lcdlib.Menu("EINSTELLUNGEN")
    changes = []
    m.add_toggle("WLAN", True, on_change=lambda v: changes.append(("WLAN", v)))
    m.add_list("MODUS", ["AUTO", "MANUELL", "AUS"], "MANUELL",
               on_change=lambda v: changes.append(("MODUS", v)))
    m.add_range("HELL", 50, 0, 100, step=10, unit="%",
                on_change=lambda v: changes.append(("HELL", v)))
    m.add("FERTIG", lambda: lcdlib.EXIT)
    return m, changes


def test_inline_values_display_and_edit(rig):
    m, changes = build()
    seen = []
    rig.keys(lambda: seen.append(rig.screen()),
             "ok",                       # WLAN -> AUS
             "down", "right",            # MODUS -> AUS
             "right",                    # wrap -> AUTO
             "down", "right", "right", "left", "right", "right",   # HELL 50 -> 80
             lambda: seen.append(rig.screen()),
             "down", "ok")
    m.run()
    first, last = seen
    assert first[1].rstrip().endswith("AN") and "MANUELL" in first[2] and "50%" in first[3]
    assert "AUS" in last[1] and "AUTO" in last[2] and "80%" in last[3]
    assert m.get_value("WLAN") is False
    assert m.get_value("MODUS") == "AUTO"
    assert m.get_value("HELL") == 80
    assert changes[:3] == [("WLAN", False), ("MODUS", "AUS"), ("MODUS", "AUTO")]
    assert m.values() == [("WLAN", False), ("MODUS", "AUTO"), ("HELL", 80)]


def test_inline_range_limits_and_counter_dialog(rig):
    m = lcdlib.Menu("X")
    m.add_range("T", 95, 0, 100, step=10)
    m.add("ENDE", lambda: lcdlib.EXIT)
    rig.keys("right", "right",          # 95 -> 100 (Grenze)
             "ok", "down", "down", "ok",  # Zähler-Dialog: 100 -> 80
             "down", "ok")
    m.run()
    assert m.get_value("T") == 80


def test_inline_set_value_errors(rig):
    m, _ = build()
    assert m.set_value("MODUS", "AUS") and m.get_value("MODUS") == "AUS"
    assert m.set_value("WLAN", 0) and m.get_value("WLAN") is False
    lcdlib.config(errors="raise")
    with pytest.raises(LCDError):
        m.set_value("MODUS", "GIBTSNICHT")
    with pytest.raises(LCDError):
        m.get_value("FERTIG")
    with pytest.raises(LCDError):
        m.add_list("LEER", [])
    with pytest.raises(LCDError):
        m.add_range("R", 0, 10, 5)
    lcdlib.config(errors="print")


def test_inline_float_range(rig):
    m = lcdlib.Menu("X")
    m.add_range("V", 3.3, 0, 5, step=0.1, unit="V", decimals=1)
    m.add("ENDE", lambda: lcdlib.EXIT)
    seen = []
    rig.keys("right", "right", lambda: seen.append(rig.screen()[1]), "down", "ok")
    m.run()
    assert m.get_value("V") == 3.5 and seen[0].rstrip().endswith("3.5V")


# ----------------------------------------------------------- Energiesparen
def test_idle_backlight_and_wake_swallows_first_press(rig):
    hits = []
    m = lcdlib.Menu("M")
    m.add("A", lambda: hits.append("A"), stay=True)
    m.add("ENDE", lambda: lcdlib.EXIT)
    lcdlib.set_idle(5)
    seen = []
    rig.keys(("wait", 6000), lambda: seen.append((rig.emu.backlight, lcdlib.is_sleeping())),
             "ok",                       # weckt nur
             lambda: seen.append((rig.emu.backlight, lcdlib.is_sleeping(), list(hits))),
             "ok",                       # führt A aus
             "down", "ok")
    m.run()
    assert seen[0] == (False, True)
    assert seen[1] == (True, False, [])
    assert hits == ["A"]
    lcdlib.set_idle(0)


def test_idle_display_mode_and_callback(rig):
    events = []
    lcdlib.set_idle(1, action="display", on_wake=lambda: events.append("wach"))
    lcdlib.print_at(0, 0, "LIVE")
    for _ in range(3):
        rig.clock.t += 600
        lcdlib.update()
    assert lcdlib.is_sleeping() and not rig.emu.display and not rig.emu.backlight
    lcdlib.wake()
    assert rig.emu.display and rig.emu.backlight and events == ["wach"]
    calls = []
    lcdlib.set_idle(1, action=lambda: calls.append(1))
    rig.clock.t += 2000
    lcdlib.update()
    assert calls == [1]
    lcdlib.set_idle(0)
    assert not lcdlib.is_sleeping()


def test_idle_keeps_backlight_off_if_it_was_off(rig):
    lcdlib.backlight_off()
    lcdlib.set_idle(1)
    rig.clock.t += 2000
    lcdlib.update()
    lcdlib.wake()
    assert not rig.emu.backlight
    lcdlib.set_idle(0)


# ------------------------------------------------- Adafruit CircuitPython
def test_adafruit_character_lcd(rig):
    from lcdlib.compat import Character_LCD_I2C
    lcd = Character_LCD_I2C(fake_machine.I2C(0), 20, 4)
    lcd.clear()
    lcd.message = "Hallo\nWelt"
    s = rig.screen()
    assert s[0].startswith("Hallo") and s[1].startswith("Welt")
    assert lcd.message == "Hallo\nWelt"
    lcd.cursor_position(5, 2)
    lcd.column_align = True
    lcd.message = "AB\nCD"
    s = rig.screen()
    assert s[2][5:7] == "AB" and s[3][5:7] == "CD"
    lcd.clear()
    lcd.text_direction = lcd.RIGHT_TO_LEFT
    lcd.cursor_position(19, 0)
    lcd.message = "ABC"
    assert rig.screen()[0].endswith("CBA")
    with pytest.raises(LCDError):
        lcd.text_direction = 5
    lcd.cursor = True
    lcd.blink = True
    assert rig.emu.cursor and rig.emu.blink and lcd.cursor and lcd.blink
    lcd.cursor = False
    lcd.blink = False
    lcd.backlight = False
    assert not rig.emu.backlight and not lcd.backlight
    lcd.backlight = True
    lcd.display = False
    assert not rig.emu.display and not lcd.display
    lcd.display = True
    lcd.move_left()
    lcd.move_right()
    assert rig.emu.shift == 0
    lcd.create_char(2, [31] * 8)
    lcd.home()
    lcd.text_direction = lcd.LEFT_TO_RIGHT
    lcd.message = "\x02"
    assert rig.emu.codes(0)[0] == 2
    lcdlib.print_at(0, 3, "LCDLIB")
    assert rig.screen()[3].startswith("LCDLIB")
