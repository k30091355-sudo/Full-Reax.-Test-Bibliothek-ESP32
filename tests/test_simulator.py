# Simulator: Anzeige eigener Ausgänge (LED an Pin.OUT, Ton per PWM)
import lcdlib
from tools import fake_machine, simulator


def test_led_und_ton_werden_angezeigt(rig):
    assert simulator.ausgaenge() == ""
    led = fake_machine.Pin(2, fake_machine.Pin.OUT)
    led.on()
    assert simulator.ausgaenge() == "● AN: Pin 2"
    lcdlib.tone(4, 1000)
    assert simulator.ausgaenge() == "● AN: Pin 2   ♪ Ton 1000 Hz an Pin 4"
    led.off()
    lcdlib.noTone(4)
    assert simulator.ausgaenge() == ""


def test_eingaenge_werden_nicht_angezeigt(rig):
    fake_machine.Pin(14, fake_machine.Pin.IN, fake_machine.Pin.PULL_UP)   # Taster: Pegel 1
    assert simulator.ausgaenge() == ""


def test_statuszeile_unter_dem_lcd(rig):
    fake_machine.Pin(2, fake_machine.Pin.OUT, value=1)
    assert simulator.render(rig.emu).splitlines()[-1] == "● AN: Pin 2"


def test_ausgang_startet_aus_wie_auf_dem_esp32(rig):
    led = fake_machine.Pin(2, fake_machine.Pin.OUT)
    assert led.value() == 0
    assert simulator.ausgaenge() == ""
