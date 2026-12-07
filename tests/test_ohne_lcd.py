# Ton, Tasten und Listen ohne angeschlossenes LCD
import pytest

import lcdlib
from lcdlib import sound, state
from lcdlib.core.errors import LCDError
from tools import fake_machine
from tools.fake_machine import PWM


@pytest.fixture
def kein_lcd(rig):
    """Wie rig (Zeit, Tasten), aber ohne LCD am Bus und ohne init()."""
    fake_machine.reset()
    state.lcd = None
    state.nav = None
    state.lcds[:] = []
    yield rig
    sound.deinit()


def test_ton_ohne_init(kein_lcd):
    assert lcdlib.tone(4, 440, 200) is True
    assert any(p == 4 and f == 440 and d > 0 for _, p, f, d in PWM.log)
    lcdlib.tone(4, 880)
    assert PWM.active[4].freq() == 880 and PWM.active[4].duty_u16() > 0
    lcdlib.noTone(4)
    assert PWM.active[4].duty_u16() == 0


def test_melodie_und_tasten_ohne_lcd(kein_lcd):
    lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
    sound.init(pin=4)
    sound.feedback()
    assert sound.play("C4 E4 G4") is True
    lcdlib.sleep_ms(2000)               # Hintergrund-Melodie läuft weiter
    assert not sound.is_playing()
    lcdlib.press("ok")
    assert lcdlib.get_button() == "ok"
    assert sound.effect("ok", wait=True) is True


def test_ton_fehler_heisst_ton_fehler(kein_lcd, capsys):
    assert sound.init() is False
    out = capsys.readouterr().out
    assert "TON-FEHLER" in out and "LCD ERROR" not in out


def test_init_ohne_lcd_bricht_normal_ab(kein_lcd):
    with pytest.raises(LCDError):
        lcdlib.init()


def test_init_required_false_laeuft_weiter(kein_lcd, capsys):
    lcd = lcdlib.init(required=False)
    assert lcd.missing is True
    assert "ohne Anzeige weiter" in capsys.readouterr().out
    lcdlib.print_at(0, 0, "HALLO")      # geht ins Leere, kein Fehler
    lcdlib.clear()
    lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
    kein_lcd.keys("ok")
    assert lcdlib.confirm("WEITER?") is True
    assert lcdlib.tone(4, 440, 100) is True


def test_mit_lcd_ist_missing_false(rig):
    assert state.lcd.missing is False
