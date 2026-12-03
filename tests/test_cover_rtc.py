# Tests: Uhrzeitmodul – Fehlerwege (kein Modul, Störungen, ungültige Zeit).
import sys
import types

import pytest

from lcdlib import rtc
from lcdlib.core.errors import set_error_mode
from tools import fake_machine


@pytest.fixture
def clk(rig):
    yield rig
    rtc.deinit()
    set_error_mode("print")


def test_without_module_everything_is_none(clk, capsys):
    assert rtc.now_str() == "--.--.---- --:--"
    assert rtc.weekday_name() is None
    assert rtc.lost_power() is True
    assert rtc.temperature() is None
    assert rtc.setm(5) is False
    assert rtc.set(2026, 12, 3, 14, 30) is False
    assert rtc.set_with_buttons() is False
    assert rtc.sync_ntp() is False
    assert "Kein Uhrzeitmodul" in capsys.readouterr().out


def test_init_errors(clk, capsys, monkeypatch):
    from lcdlib.core import i2c

    def bad(*a, **k):
        raise ValueError("Pin kaputt")
    monkeypatch.setattr(i2c, "create_i2c", bad)
    assert rtc.init(sda=4, scl=5) is False
    monkeypatch.undo()
    emu = fake_machine.attach_rtc("DS3231")
    emu.fail = True
    assert rtc.init() is False
    out = capsys.readouterr().out
    assert "Pin kaputt" in out and "antwortet nicht richtig" in out


def test_read_errors_and_invalid_time(clk, capsys, monkeypatch):
    emu = fake_machine.attach_rtc("PCF8563")
    assert rtc.init() is True
    assert rtc.temperature() is None             # nur DS3231
    emu.fail = True
    assert rtc.now() is None
    assert rtc.lost_power() is True
    emu.fail = False
    c = rtc._s["chip"]
    monkeypatch.setattr(c, "read", lambda: (2000, 0, 0, 0, 0, 0))
    assert rtc.now() == (2000, 0, 0, 0, 0, 0)    # ungültig: roh zurück
    assert rtc.sync_system() is False
    monkeypatch.undo()
    rtc.seth(9)                                  # gültig: stellt nur die Stunde
    assert rtc.geth() == 9
    out = capsys.readouterr().out
    assert "nur beim DS3231" in out and "antwortet nicht" in out


def test_set_part_on_new_module_uses_default_date(clk, monkeypatch):
    fake_machine.attach_rtc("DS3231")
    rtc.init()
    c = rtc._s["chip"]
    real = c.read
    calls = [0]

    def first_invalid():
        calls[0] += 1
        return (2000, 0, 0, 0, 0, 0) if calls[0] == 1 else real()
    monkeypatch.setattr(c, "read", first_invalid)
    assert rtc.setm(15) is True
    monkeypatch.undo()
    assert rtc.now()[:5] == (2026, 1, 1, 0, 15)


def test_tick_resync_error_and_update(clk, monkeypatch):
    fake_machine.attach_rtc("DS3231")
    rtc.init()

    def bad():
        raise OSError("weg")
    monkeypatch.setattr(rtc, "sync_system", bad)
    rtc._s["last_sync"] = 0
    rtc.update(10 ** 9)
    assert rtc._s["last_sync"] == 10 ** 9
    monkeypatch.undo()
    rtc.update()                                 # nicht fällig: nichts passiert


def test_sync_system_without_machine_rtc(clk, monkeypatch):
    fake_machine.attach_rtc("DS3231")
    rtc.init(sync=False)

    class NoRTC:
        def datetime(self, t):
            raise OSError("keine Systemuhr")
    monkeypatch.setattr(fake_machine, "RTC", NoRTC)
    assert rtc.sync_system() is False


def test_sync_ntp_with_host(clk, monkeypatch):
    fake_machine.attach_rtc("DS3231")
    rtc.init()
    fake = types.ModuleType("ntptime")
    fake.host = None
    fake.time = lambda: 1796313600               # 2026-12-03 00:00 UTC (Unix)
    monkeypatch.setitem(sys.modules, "ntptime", fake)
    import time
    monkeypatch.setattr(time, "gmtime", lambda s: (2026, 12, 3, 13, 0, 0, 3, 337))
    assert rtc.sync_ntp(host="pool.ntp.org") is True
    assert fake.host == "pool.ntp.org"
    assert rtc.now()[:5] == (2026, 12, 3, 14, 0)
