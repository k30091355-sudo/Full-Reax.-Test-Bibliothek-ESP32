# Timing-Prüfung nach HD44780-Datenblatt.
# Jedes I²C-Byte kostet Buszeit (9 Takte + Start/Adresse/Stop je Paket),
# timing.sleep_ms() lässt Zeit vergehen. Für jeden Befehl wird geprüft, ob
# das LCD fertig war, bevor das nächste Halbbyte übernommen wurde.
import pytest

import lcdlib
from lcdlib.utils import timing
from tools import fake_machine

CLEAR_US = 1520
CMD_US = 37
DATA_US = 41


class TimedBus:
    def __init__(self, freq):
        self.us = 0.0
        self.bit_us = 1e6 / freq
        self.events = []        # (zeit_us, art, wert)

    def sleep_ms(self, ms):
        self.us += ms * 1000

    def install(self, monkeypatch, emu):
        bus = self
        orig_write = fake_machine.I2C.writeto
        orig_cmd = emu._command
        orig_data = emu._data
        orig_latch = emu._latch

        def writeto(i2c, addr, data):
            bus.us += 20 * bus.bit_us             # Start + Adresse + Stop
            dev = fake_machine._I2CBase.devices.get(addr)
            for b in bytes(data):
                bus.us += 9 * bus.bit_us
                dev.port_write(b)
            return len(data)

        def latch(nibble, rs):
            if not emu.four_bit:
                bus.events.append((bus.us, "init", nibble))
            else:
                bus.events.append((bus.us, "nibble", nibble))
            orig_latch(nibble, rs)

        def command(c):
            bus.events.append((bus.us, "cmd", c))
            orig_cmd(c)

        def data(v):
            bus.events.append((bus.us, "data", v))
            orig_data(v)
        monkeypatch.setattr(fake_machine.I2C, "writeto", writeto)
        monkeypatch.setattr(emu, "_latch", latch)
        monkeypatch.setattr(emu, "_command", command)
        monkeypatch.setattr(emu, "_data", data)
        monkeypatch.setattr(timing, "sleep_ms", bus.sleep_ms)


def check(events):
    problems = []
    inits = [e for e in events if e[1] == "init"]
    assert inits and inits[0][0] >= 40000, "nach dem Einschalten < 40 ms gewartet"
    need = {0: 4100, 1: 100}
    for i in range(1, len(inits)):
        gap = inits[i][0] - inits[i - 1][0]
        if gap < need.get(i - 1, CMD_US):
            problems.append("Init-Schritt {}: nur {:.0f} µs".format(i, gap))
    busy_until = None
    what = None
    for t, kind, v in events:
        if kind == "nibble" or kind == "init":
            if busy_until is not None and t < busy_until:
                problems.append("{} noch beschäftigt ({:.0f} µs zu früh)".format(
                    what, busy_until - t))
            if kind == "init":
                busy_until = None
        elif kind == "cmd":
            busy_until = t + (CLEAR_US if v in (1, 2, 3) else CMD_US)
            what = "Befehl 0x{:02X}".format(v)
        elif kind == "data":
            busy_until = t + DATA_US
            what = "Daten"
    return problems


@pytest.mark.parametrize("freq", [100000, 400000])
@pytest.mark.parametrize("size", [(20, 4), (16, 2)])
def test_hd44780_timing(monkeypatch, freq, size):
    cols, rows = size
    fake_machine.reset()
    emu = fake_machine.attach_lcd(cols, rows, 0x27)
    bus = TimedBus(freq)
    bus.install(monkeypatch, emu)
    lcdlib.init(cols=cols, rows=rows, i2c_freq=freq, errors="raise")
    lcdlib.print_at(0, 0, "ÄÖÜ äöü ß° TEST")
    lcdlib.clear()
    lcdlib.create_char(0, [31] * 8)
    lcdlib.print_at(0, 1, "\x00 Hallo Welt 1234567890")
    lcdlib.home()
    lcdlib.cursor_on()
    lcdlib.cursor_blink(True)
    lcdlib.scroll_left()
    lcdlib.redraw()
    lcdlib.backlight_off()
    lcdlib.backlight_on()
    lcdlib.command(0x01)
    lcdlib.reinit()
    for i in range(20):
        lcdlib.print_at(0, rows - 1, "Wert {:5d}".format(i * 37))
    problems = check(bus.events)
    assert problems == [], "\n".join(problems[:10])
    lcdlib.deinit(clear=False)


def test_timing_checker_detects_violation(monkeypatch):
    """Gegenprobe: ohne Pause nach clear() muss der Prüfer anschlagen."""
    from lcdlib.core import driver
    fake_machine.reset()
    emu = fake_machine.attach_lcd(20, 4, 0x27)
    bus = TimedBus(100000)
    bus.install(monkeypatch, emu)
    lcdlib.init(errors="raise")
    assert len(bus.events) > 10
    orig = driver.HD44780.command

    def fast_command(self, cmd):
        self._send(bytes((cmd & 0xFF,)), False)      # ohne Wartezeit
    monkeypatch.setattr(driver.HD44780, "command", fast_command)
    lcdlib.print_at(0, 0, "X")
    lcdlib.command(0x01)
    lcdlib.print_at(0, 0, "Y")
    problems = check(bus.events)
    assert any("0x01" in p for p in problems), problems
    monkeypatch.setattr(driver.HD44780, "command", orig)
    lcdlib.deinit(clear=False)


def _load_timing_with(time_module, name):
    import importlib.util
    import os
    import sys
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "lcdlib", "utils", "timing.py")
    old = sys.modules["time"]
    sys.modules["time"] = time_module
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.modules["time"] = old
    return mod


def test_timing_uses_micropython_functions():
    import types
    calls = []
    mp = types.ModuleType("time")
    mp.ticks_ms = lambda: 1234
    mp.ticks_diff = lambda a, b: (a - b) & 0x3FFFFFFF
    mp.sleep_ms = calls.append
    t = _load_timing_with(mp, "timing_mp")
    assert t.ticks_ms() == 1234
    assert t.ticks_diff(1, 2) == 0x3FFFFFFF          # Überlauf wie auf dem ESP32
    t.sleep_ms(5.7)
    assert calls == [5]


def test_timing_pc_functions():
    import time as real
    t = _load_timing_with(real, "timing_pc")
    a = t.ticks_ms()
    t.sleep_ms(1)
    assert t.ticks_diff(t.ticks_ms(), a) >= 1
