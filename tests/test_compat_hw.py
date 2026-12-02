# Tests: Kompatibilität mit anderen LCD-Bibliotheken, Adapter-Pinbelegung,
# I²C-Störungen, WLAN (simuliert), SD-Karten-Start (simuliert), I²C-Fallback
import sys

import pytest

import lcdlib
from lcdlib import state
from lcdlib.core.errors import LCDError
from tools import fake_machine, fake_network

sys.modules["network"] = fake_network


# ------------------------------------------------------------- python_lcd
def test_python_lcd_I2cLcd(rig):
    from lcdlib.compat import I2cLcd
    i2c = fake_machine.I2C(0)
    lcd = I2cLcd(i2c, 0x27, 4, 20)
    lcd.clear()
    lcd.putstr("Hallo\nWelt")
    s = rig.screen()
    assert s[0].startswith("Hallo") and s[1].startswith("Welt")
    lcd.move_to(18, 2)
    lcd.putstr("ABCD")                 # automatischer Umbruch
    s = rig.screen()
    assert s[2].endswith("AB") and s[3].startswith("CD")
    lcd.move_to(0, 3)
    lcd.putstr("X" * 20 + "\nY")       # \n direkt nach Umbruch wird ignoriert
    assert rig.screen()[0].startswith("Y")
    lcd.custom_char(0, bytearray([0, 10, 31, 31, 14, 4, 0, 0]))
    lcd.putchar(chr(0))
    lcd.show_cursor()
    assert rig.emu.cursor
    lcd.blink_cursor_on()
    assert rig.emu.blink
    lcd.blink_cursor_off()
    lcd.hide_cursor()
    lcd.backlight_off()
    assert not rig.emu.backlight
    lcd.backlight_on()
    lcd.display_off()
    lcd.display_on()
    lcd.hal_write_command(0x01)
    lcd.hal_write_data(0x41)
    assert rig.emu.screen_text()[0].startswith("A")
    # danach funktionieren auch alle lcdlib-Funktionen
    lcdlib.print_at(0, 1, "LCDLIB")
    assert rig.screen()[1].startswith("LCDLIB")


# ----------------------------------------------------- LiquidCrystal_I2C
def test_arduino_liquidcrystal_names(rig):
    from lcdlib.compat import LiquidCrystal_I2C
    lcd = LiquidCrystal_I2C(0x27, 20, 4)
    lcd.init()
    lcd.backlight()
    lcd.setCursor(0, 0)
    lcd.print("Hallo")
    lcd.setCursor(2, 1)
    lcd.print(255, 16)
    lcd.write(0x41)
    s = rig.screen()
    assert s[0].startswith("Hallo") and s[1].startswith("  FFA")
    lcd.createChar(1, [0, 10, 31, 31, 14, 4, 0, 0])
    lcd.setCursor(0, 2)
    lcd.write(1)
    assert rig.emu.codes(2)[0] == 1
    lcd.cursor()
    lcd.blink()
    assert rig.emu.cursor and rig.emu.blink
    lcd.noBlink()
    lcd.noCursor()
    lcd.noBacklight()
    assert not rig.emu.backlight
    lcd.setBacklight(1)
    assert rig.emu.backlight
    lcd.noDisplay()
    assert not rig.emu.display
    lcd.display()
    lcd.scrollDisplayLeft()
    lcd.scrollDisplayRight()
    lcd.autoscroll()
    lcd.noAutoscroll()
    lcd.rightToLeft()
    lcd.leftToRight()
    lcd.home()
    lcd.clear()
    assert rig.screen()[0].strip() == ""
    lcd.begin(16, 2)


# ----------------------------------------------------------------- RPLCD
def test_rplcd_charlcd(rig):
    from lcdlib.compat import CharLCD
    lcd = CharLCD("PCF8574", 0x27, cols=20, rows=4)
    lcd.write_string("Zeile 1\r\nZeile 2")
    assert rig.screen()[1].startswith("Zeile 2")
    lcd.cursor_pos = (2, 3)             # (Zeile, Spalte)
    lcd.write_string("X")
    assert rig.screen()[2][3] == "X"
    assert lcd.cursor_pos == (2, 4)
    lcd.cursor_mode = "blink"
    assert rig.emu.blink
    lcd.cursor_mode = "line"
    assert rig.emu.cursor and not rig.emu.blink
    lcd.cursor_mode = "hide"
    assert lcd.cursor_mode == "hide"
    lcd.display_enabled = False
    assert not lcd.display_enabled
    lcd.display_enabled = True
    lcd.backlight_enabled = False
    assert not lcd.backlight_enabled and not rig.emu.backlight
    lcd.backlight_enabled = True
    lcd.shift_display(-2)
    lcd.shift_display(1)
    assert rig.emu.shift == -1
    lcd.create_char(0, [0] * 8)
    lcd.cursor_pos = (3, 0)
    lcd.crlf()
    assert lcd.cursor_pos == (0, 0)
    lcd.lf()
    lcd.cr()
    lcd.home()
    lcd.write_string("ein sehr langer Text der umbricht")
    assert rig.screen()[1].startswith(" der umbricht")
    lcd.close(clear=True)


# ------------------------------------------------------------ Adapter
@pytest.mark.parametrize("mapname", ["STANDARD", "ALT"])
def test_pin_maps(mapname):
    from lcdlib.core.driver import PIN_MAPS
    fake_machine.reset()
    emu = fake_machine.attach_lcd(20, 4, 0x27, pin_map=PIN_MAPS[mapname])
    lcdlib.init(pin_map=mapname)
    lcdlib.print("ÄRGER 123")
    assert emu.screen_text({})[0].startswith("#RGER 123")
    assert emu.backlight
    lcdlib.backlight_off()
    assert not emu.backlight


def test_custom_pin_map_dict_and_inverted_backlight():
    m = {"rs": 7, "rw": 6, "en": 5, "bl": 4, "d4": 3, "d5": 2, "d6": 1, "d7": 0}
    fake_machine.reset()
    emu = fake_machine.attach_lcd(16, 2, 0x27, pin_map=m, backlight_active_low=True)
    lcdlib.init(cols=16, rows=2, pin_map=m, backlight_active_low=True)
    lcdlib.print("OK")
    assert emu.screen_text()[0].startswith("OK")
    assert emu.backlight
    lcdlib.backlight_off()
    assert not emu.backlight


def test_invalid_pin_map():
    fake_machine.reset()
    fake_machine.attach_lcd()
    with pytest.raises(LCDError):
        lcdlib.init(pin_map={"rs": 0, "en": 0})
    with pytest.raises(LCDError):
        lcdlib.init(pin_map="GIBTSNICHT")


def test_i2c_glitch_is_retried(rig):
    rig.emu.fail_next = 2               # zwei Störungen hintereinander
    lcdlib.print_at(0, 0, "TROTZDEM")
    assert rig.screen()[0].startswith("TROTZDEM")
    assert state.lcd.driver.errors == 2
    rig.emu.fail_next = 10              # dauerhaft weg -> klare Meldung
    with pytest.raises(LCDError) as e:
        lcdlib.print_at(0, 1, "X")
    assert "Keine Antwort" in str(e.value)
    rig.emu.fail_next = 0


def test_i2c_scan_without_lcd(capsys):
    fake_machine.reset()
    assert lcdlib.scan_i2c() == []
    assert "Keine I2C-Geräte" in capsys.readouterr().out
    with pytest.raises(LCDError) as e:
        lcdlib.init()
    assert "Keine I2C-Geräte" in str(e.value)
    with pytest.raises(LCDError):
        lcdlib.init(address=None)


def test_i2c_softi2c_fallback(monkeypatch):
    from lcdlib.core import i2c as i2cmod

    class BadI2C:
        def __init__(self, *a, **k):
            raise ValueError("kein Hardware-I2C")
    fake_machine.reset()
    fake_machine.attach_lcd()
    monkeypatch.setattr(fake_machine, "I2C", BadI2C)
    bus = i2cmod.create_i2c(21, 22)
    assert bus.scan() == [0x27]


def test_reinit_restores_content_and_chars(rig):
    lcdlib.create_char(3, [1, 2, 3, 4, 5, 6, 7, 8])
    lcdlib.print_at(0, 0, "ÜBER")
    lcdlib.write_char(3, 5, 0)
    rig.emu.ddram[:] = bytearray([0x20] * 128)   # z. B. Spannungseinbruch
    rig.emu.cgram[:] = bytearray(64)
    lcdlib.reinit()
    assert rig.screen()[0].startswith("ÜBER")
    assert rig.emu.glyph(3) == bytes([1, 2, 3, 4, 5, 6, 7, 8])


# ------------------------------------------------------------------ WLAN
def test_wifi_connect_and_status(rig):
    from lcdlib import transfer
    fake_network.reset()
    ip = transfer.connect("MeinWLAN", "geheim")
    assert ip == fake_network.WLAN.ip
    assert transfer.is_connected() and transfer.ip() == ip
    assert rig.screen()[0].startswith("WLAN OK")
    assert transfer.connect("MeinWLAN", "geheim") == ip     # schon verbunden
    transfer.disconnect()
    assert not transfer.is_connected() and transfer.ip() is None


def test_wifi_connect_timeout(rig):
    from lcdlib import transfer
    fake_network.reset()
    fake_network.WLAN.will_connect = False
    assert transfer.connect("FALSCH", "x", timeout_s=2) is None
    assert rig.screen()[0].startswith("WLAN FEHLER")
    fake_network.reset()


def test_sync_time_fails_gracefully(capsys):
    from lcdlib import transfer
    assert transfer.sync_time() is False      # kein ntptime am PC
    assert "fehlgeschlagen" in capsys.readouterr().out


# ------------------------------------------------------- SD-Karte (echt)
class FakeCard:
    def __init__(self, **kw):
        self.kw = kw
        self.deinit_called = False

    def deinit(self):
        self.deinit_called = True


def test_sd_real_card_mount_and_format(monkeypatch, tmp_path, rig):
    from lcdlib import sd
    from lcdlib.sd import manager
    mounts = {}
    monkeypatch.setattr(fake_machine, "SDCard", FakeCard, raising=False)

    def mount(card, path):
        mounts[path] = card
    monkeypatch.setattr(manager.os, "mount", mount, raising=False)
    monkeypatch.setattr(manager.os, "umount", lambda p: mounts.pop(p), raising=False)

    class Vfs:
        formatted = []

        @staticmethod
        def mkfs(card):
            Vfs.formatted.append(card)
    monkeypatch.setattr(manager.os, "VfsFat", Vfs, raising=False)
    sd.deinit()
    assert sd.init(sck=14, miso=12, mosi=13, cs=15)
    card = mounts["/sd"]
    assert card.kw["cs"].num == 15 and card.kw["slot"] == 2
    assert sd.is_mounted() and sd.root() == "/sd"
    assert sd.format(confirm="JA")
    assert Vfs.formatted == [card] and "/sd" in mounts
    rig.keys("ok")                                 # Standard ist NEIN -> Abbruch
    assert sd.format() is False
    rig.keys("up", "ok", "up", "ok")               # JA, JA
    assert sd.format() is True
    sd.deinit()
    assert card.deinit_called and not sd.is_mounted()


def test_sd_no_card_error(monkeypatch):
    from lcdlib import sd

    class NoCard:
        def __init__(self, **kw):
            raise OSError("timeout")
    monkeypatch.setattr(fake_machine, "SDCard", NoCard, raising=False)
    sd.deinit()
    with pytest.raises(LCDError) as e:
        sd.init(cs=5)
    assert "Keine SD-Karte" in str(e.value) and "CS=5" in str(e.value)


def test_sd_format_without_lcd_needs_confirm(tmp_path, capsys):
    from lcdlib import sd
    lcdlib.deinit()
    state.lcd = None
    sd.deinit()
    sd.init(folder=str(tmp_path / "x"))
    assert sd.format() is False
    assert 'confirm="JA"' in capsys.readouterr().out
    with pytest.raises(LCDError):
        sd.format(confirm="JA")              # Ordner-Modus: keine Karte
    sd.deinit()


# ------------------------------------------------------------- Benchmark
def test_benchmark_lcdlib_is_faster():
    from tools import benchmark
    for title, lib, classic in benchmark.run():
        assert lib[1] < classic[1], title          # weniger Bytes
        assert lib[3] + lib[2] < classic[3] + classic[2], title
    fake_machine.I2C.writeto = benchmark._orig


# ------------------------------------- Beispiel aus docs/CODE.md (eigene Ansicht)
def test_doc_custom_screen(rig):
    class Zaehler(lcdlib.Screen):
        def __init__(self):
            lcdlib.Screen.__init__(self)
            self.n = 0
            self.repeat_keys = ("up", "down")

        def draw(self, lcd):
            lcd.renderer.text(0, 0, "ZÄHLER")
            lcd.renderer.text(0, 1, "Wert: {}".format(self.n))

        def handle(self, name, kind):
            if name == "up":
                self.n += 1
                return True
            if name == "down":
                self.n -= 1
                return True
            if name == "ok":
                self.close(self.n)
                return True
            return False

    seen = []
    rig.keys("up", "up", "up", lambda: seen.append(rig.screen()[:2]), "down", "ok")
    assert lcdlib.run(Zaehler()) == 2
    assert seen[0][0].startswith("ZÄHLER") and seen[0][1].startswith("Wert: 3")


def test_doc_menu_test_example(rig):
    m = lcdlib.Menu("TEST")
    m.add("A", lambda: lcdlib.EXIT)
    rig.keys("ok")
    m.run()
    assert rig.screen()[0].strip() == ""


def test_wifi_wrong_password_detected_fast(rig):
    from lcdlib import transfer
    fake_network.reset()
    fake_network.WLAN.fail_status = fake_network.STAT_WRONG_PASSWORD
    t0 = rig.clock.t
    assert transfer.connect("NETZ", "falsch", timeout_s=15) is None
    assert rig.clock.t - t0 < 1000                     # nicht 15 s gewartet
    assert "FALSCHES PASSWORT" in rig.screen()[2]
    fake_network.reset()


def test_wifi_internal_error_is_retried(rig):
    from lcdlib import transfer
    fake_network.reset()
    fake_network.WLAN.busy = True
    assert transfer.connect("NETZ", "x") == fake_network.WLAN.ip
    transfer.disconnect()
    fake_network.reset()
