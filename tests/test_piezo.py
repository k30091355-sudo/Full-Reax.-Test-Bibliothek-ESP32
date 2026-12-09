# Tests: lcdlib.piezo – direkter, verzögerungsfreier Piezo
import pytest

import lcdlib
from lcdlib import piezo, sound
from tools.fake_machine import PWM, Pin


@pytest.fixture
def pz(rig):
    yield rig
    piezo.ende()
    sound.deinit()


def test_an_aus_sofort_ohne_warten(pz):
    t0 = pz.clock.t
    assert piezo.an(4) is True
    assert pz.clock.t == t0                       # kein Warten
    assert PWM.sounding(4) == piezo.STANDARD_HZ
    assert piezo.ist_an(4)
    piezo.aus(4)
    assert PWM.sounding(4) == 0 and not piezo.ist_an(4)


def test_pwm_wird_nur_einmal_angelegt(pz):
    piezo.an(4, 1000)
    obj = PWM.active[4]
    piezo.aus(4)
    piezo.an(4, 1000)
    piezo.an(4, 1500)
    assert PWM.active[4] is obj                   # kein neues PWM = keine Latenz
    assert obj.freq() == 1500


def test_bereit_legt_vorher_an(pz):
    assert piezo.bereit(4) is True
    assert 4 in PWM.active and PWM.sounding(4) == 0
    n = len(PWM.log)
    piezo.an(4)
    assert len(PWM.log) == n + 1                  # nur noch duty umschalten


def test_ton_mit_dauer_wartet_genau(pz):
    t0 = pz.clock.t
    assert piezo.ton(4, 440, 500) is True
    assert pz.clock.t - t0 == 500
    assert PWM.sounding(4) == 0
    an = [e for e in PWM.log if e[1] == 4 and e[3] > 0]
    assert an and an[0][2] == 440


def test_piep_und_alarm(pz):
    t0 = pz.clock.t
    piezo.piep(4)
    assert pz.clock.t - t0 == 100
    piezo.alarm(4, mal=2)
    tone_starts = [e for e in PWM.log if e[1] == 4 and e[3] > 0]
    assert len(tone_starts) == 3
    assert PWM.sounding(4) == 0


def test_ton_ohne_dauer_ist_dauerton(pz):
    piezo.ton(4, 880)
    assert PWM.sounding(4) == 880


def test_melodie(pz):
    assert piezo.melodie(4, [(262, 200), (0, 100), (330, 200)]) is True
    freqs = [e[2] for e in PWM.log if e[1] == 4 and e[3] > 0]
    assert freqs == [262, 330]
    assert PWM.sounding(4) == 0
    assert piezo.melodie(4, "C4 E4 G4") is True


def test_melodie_fehler(pz, capsys):
    assert piezo.melodie(4, "X9 Q") is False
    assert "TON-FEHLER" in capsys.readouterr().out


def test_lautstaerke(pz):
    piezo.an(4)
    laut = PWM.active[4].duty_u16()
    piezo.lautstaerke(5)
    assert 0 < PWM.active[4].duty_u16() < laut
    assert piezo.lautstaerke() == 5
    piezo.lautstaerke(0)
    piezo.an(4)
    assert PWM.active[4].duty_u16() == 0
    piezo.lautstaerke(99)
    assert piezo.lautstaerke() == 10


def test_aus_ohne_pin_macht_alle_aus(pz):
    piezo.an(4)
    piezo.an(5, 1000)
    piezo.aus()
    assert PWM.sounding() == 0


def test_aktiver_summer(pz):
    assert piezo.aktiv(13) is True
    piezo.an(13)
    assert Pin._levels.get(13) == 1 or piezo.ist_an(13)
    piezo.aus(13)
    assert not piezo.ist_an(13)
    assert 13 not in PWM.active


@pytest.mark.parametrize("pin, wort", [
    ("4", "Zahl"), (None, "Zahl"), (True, "Zahl"), (35, "nur LESEN"), (99, "gibt es nicht"),
])
def test_falsche_pins(pz, capsys, pin, wort):
    assert piezo.an(pin) is False
    out = capsys.readouterr().out
    assert "TON-FEHLER" in out and wort in out


def test_pin_von_taste_oder_lcd(pz, capsys):
    lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
    assert piezo.an(27) is False
    assert "Taste 'ok'" in capsys.readouterr().out
    assert piezo.an(21) is False
    assert "LCD" in capsys.readouterr().out


@pytest.mark.parametrize("hz, ok", [(0, True), (-5, True), (440.7, True), ("abc", False),
                                    (30000, False), (None, False)])
def test_frequenzen(pz, capsys, hz, ok):
    assert piezo.an(4, hz) is ok
    if hz in (0, -5):
        assert PWM.sounding(4) == 0


def test_falsche_dauer(pz, capsys):
    assert piezo.ton(4, 440, -1) is False
    assert piezo.ton(4, 440, "lang") is False
    assert "Dauer" in capsys.readouterr().out


def test_sound_und_piezo_teilen_pin(pz):
    sound.init(pin=4)
    sound.tone(440)
    piezo.an(4, 1000)                       # piezo übernimmt den Pin
    assert not sound.is_ready()
    assert PWM.sounding(4) == 1000
    sound.init(pin=4)                       # sound holt ihn sich zurück
    assert 4 not in piezo._pwm
    sound.tone(660)
    assert PWM.sounding(4) == 660


def test_absturz_macht_piezo_aus(pz, capsys):
    def Programm():
        piezo.an(4)
        raise ValueError("kaputt")
    lcdlib.run(Programm)
    assert PWM.sounding(4) == 0


def test_englische_namen(pz):
    piezo.on(4)
    assert PWM.sounding(4)
    piezo.off(4)
    piezo.beep(4)
    assert piezo.tone is piezo.ton and piezo.stop is piezo.aus


def test_ohne_lcd(kein_lcd_piezo):
    assert piezo.piep(4) is True


@pytest.fixture
def kein_lcd_piezo(rig):
    from lcdlib import state
    state.lcd = None
    state.nav = None
    state.lcds[:] = []
    yield rig
    piezo.ende()
