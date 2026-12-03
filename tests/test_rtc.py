# Uhrzeitmodul: Kalender, Treiber DS3231/DS1307/PCF8563, Sommerzeit, Stellen.
import datetime
import sys
import types

import pytest

import lcdlib
from lcdlib import rtc
from lcdlib.core.errors import LCDError, set_error_mode
from lcdlib.rtc import calendar as cal
from tools import fake_machine


@pytest.fixture
def clk(rig):
    yield rig
    rtc.deinit()
    set_error_mode("print")


def raises(fn, *a, **k):
    set_error_mode("raise")
    try:
        with pytest.raises(LCDError) as e:
            fn(*a, **k)
        return str(e.value)
    finally:
        set_error_mode("print")


# ================================================================ Kalender
def test_calendar_against_datetime():
    d = datetime.date(1999, 12, 25)
    while d < datetime.date(2101, 3, 1):
        days = cal.days_from_civil(d.year, d.month, d.day)
        assert days == (d - datetime.date(1970, 1, 1)).days
        assert cal.civil_from_days(days) == (d.year, d.month, d.day)
        assert cal.weekday(d.year, d.month, d.day) == d.weekday()
        d += datetime.timedelta(days=13)
    t = (2026, 12, 31, 23, 59, 59)
    assert cal.add_seconds(t, 1) == (2027, 1, 1, 0, 0, 0)
    assert cal.to_seconds((2000, 1, 1, 0, 0, 0)) == 0
    assert cal.from_seconds(cal.to_seconds((2024, 2, 29, 12, 1, 2))) == (2024, 2, 29, 12, 1, 2)


def test_check_and_months():
    assert cal.check((2026, 2, 29, 0, 0, 0)).startswith("Tag 29")
    assert cal.check((2028, 2, 29, 0, 0, 0)) is None
    assert "Monat" in cal.check((2026, 13, 1, 0, 0, 0))
    assert "Stunde" in cal.check((2026, 1, 1, 24, 0, 0))
    assert "Jahr" in cal.check((1999, 1, 1, 0, 0, 0))
    assert cal.days_in_month(1900, 2) == 28 and cal.days_in_month(2000, 2) == 29


@pytest.mark.parametrize("year,march,october", [
    (2025, 30, 26), (2026, 29, 25), (2027, 28, 31), (2028, 26, 29)])
def test_summer_time_dates(year, march, october):
    assert cal.last_sunday(year, 3) == march
    assert cal.last_sunday(year, 10) == october
    # Umstellung: 02:00 Normalzeit -> 03:00 Sommerzeit
    assert cal.standard_to_local((year, 3, march, 1, 59, 59)) == (year, 3, march, 1, 59, 59)
    assert cal.standard_to_local((year, 3, march, 2, 0, 0)) == (year, 3, march, 3, 0, 0)
    # Zurück: 03:00 Sommerzeit -> 02:00 Normalzeit
    assert cal.standard_to_local((year, 10, october, 1, 59, 59)) == (year, 10, october, 2, 59, 59)
    assert cal.standard_to_local((year, 10, october, 2, 0, 0)) == (year, 10, october, 2, 0, 0)
    assert cal.local_to_standard((year, 7, 1, 12, 0, 0)) == (year, 7, 1, 11, 0, 0)
    assert cal.local_to_standard((year, 12, 1, 12, 0, 0)) == (year, 12, 1, 12, 0, 0)


# ================================================================ Treiber
@pytest.mark.parametrize("kind", ["DS3231", "DS1307", "PCF8563"])
def test_detect_read_and_run(clk, kind):
    chip = fake_machine.attach_rtc(kind, (2026, 12, 3, 14, 30, 0))
    assert rtc.init() is True
    assert rtc.chip() == kind
    assert rtc.now() == (2026, 12, 3, 14, 30, 0)        # Dezember: Winterzeit
    clk.clock.t += 65000
    assert rtc.now() == (2026, 12, 3, 14, 31, 5)
    assert rtc.now_str() == "03.12.2026 14:31:05"
    assert rtc.now_str(seconds=False) == "03.12.2026 14:31"
    assert rtc.weekday() == 3 and rtc.weekday_name() == "Donnerstag"
    assert rtc.weekday_name(short=True) == "DO"
    assert not rtc.lost_power()
    assert chip.reads > 0
    # Stellen landet in den Registern
    rtc.set(2027, 1, 15, 8, 5, 9)
    assert chip.current() == datetime.datetime(2027, 1, 15, 8, 5, 9)
    assert rtc.now() == (2027, 1, 15, 8, 5, 9)


def test_chip_given_explicitly_and_wrong(clk):
    fake_machine.attach_rtc("DS3231")
    assert rtc.init(chip="ds1307") is True and rtc.chip() == "DS1307"
    assert "PCF8563 nicht gefunden" in raises(rtc.init, chip="PCF8563")
    assert "unbekannt" in raises(rtc.init, chip="XYZ")


def test_not_found(clk):
    msg = raises(rtc.init)
    assert "Kein Uhrzeitmodul" in msg and "0x27" in msg
    assert "Kein Uhrzeitmodul" in raises(rtc.now)


def test_twelve_hour_register():
    from lcdlib.rtc.chips import _hour
    assert _hour(0x40 | 0x12) == 0          # 12 AM
    assert _hour(0x40 | 0x20 | 0x12) == 12  # 12 PM
    assert _hour(0x40 | 0x20 | 0x03) == 15
    assert _hour(0x23) == 23


def test_temperature(clk):
    fake_machine.attach_rtc("DS3231")
    rtc.init()
    assert rtc.temperature() == 21.5
    fake_machine._I2CBase.devices[0x68].regs[0x11] = 0xFE      # -2 °C
    fake_machine._I2CBase.devices[0x68].regs[0x12] = 0x40
    assert rtc.temperature() == -1.75
    rtc.deinit()
    fake_machine.attach_rtc("DS1307")
    rtc.init()
    assert "nur beim DS3231" in raises(rtc.temperature)


# ================================================================ Sommerzeit
def test_summer_time_reading_and_setting(clk):
    chip = fake_machine.attach_rtc("DS3231", (2026, 7, 1, 11, 0, 0))   # Modul: Normalzeit
    rtc.init()
    assert rtc.now() == (2026, 7, 1, 12, 0, 0) and rtc.is_summer_time()
    rtc.set(2026, 7, 1, 18, 0, 0)                     # Wanduhr 18 Uhr
    assert chip.current() == datetime.datetime(2026, 7, 1, 17, 0, 0)
    rtc.init(summer_time=False)
    assert rtc.now() == (2026, 7, 1, 17, 0, 0) and not rtc.is_summer_time()


def test_switch_to_summer_time_while_running(clk):
    fake_machine.attach_rtc("DS3231", (2026, 3, 29, 1, 59, 50))
    rtc.init()
    assert rtc.now() == (2026, 3, 29, 1, 59, 50)
    clk.clock.t += 10000
    assert rtc.now() == (2026, 3, 29, 3, 0, 0)


# ================================================================ Systemuhr
def test_system_clock_synced_and_resynced(clk, monkeypatch):
    monkeypatch.setattr(rtc, "RESYNC_MS", 60000)
    fake_machine.attach_rtc("DS3231", (2026, 12, 3, 14, 30, 0))
    rtc.init()
    assert fake_machine.RTC.value == (2026, 12, 3, 3, 14, 30, 0, 0)
    fake_machine.RTC.value = None
    lcdlib.sleep_ms(rtc.RESYNC_MS - 1000)
    assert fake_machine.RTC.value is None
    lcdlib.sleep_ms(2000)                                # automatisch nachgestellt
    assert fake_machine.RTC.value[:3] == (2026, 12, 3)
    assert fake_machine.RTC.value[4:6] == (14, 31)
    rtc.init(sync=False)
    fake_machine.RTC.value = None
    lcdlib.sleep_ms(rtc.RESYNC_MS + 1000)
    assert fake_machine.RTC.value is None


# ================================================================ Strom weg
@pytest.mark.parametrize("kind", ["DS3231", "DS1307", "PCF8563"])
def test_lost_power(clk, kind, capsys):
    chip = fake_machine.attach_rtc(kind, lost_power=True)
    rtc.init()
    assert "ungültig" in capsys.readouterr().out
    assert rtc.lost_power()
    assert fake_machine.RTC.value is None                # Systemuhr nicht verstellt
    rtc.set(2026, 12, 24, 18, 0)
    assert not rtc.lost_power()
    assert chip.current() == datetime.datetime(2026, 12, 24, 18, 0, 0)
    clk.clock.t += 3000
    assert rtc.now() == (2026, 12, 24, 18, 0, 3)          # läuft wieder


def test_set_errors(clk):
    fake_machine.attach_rtc("DS3231")
    rtc.init()
    assert "Tag 31" in raises(rtc.set, 2026, 4, 31, 12, 0)
    assert "nur Zahlen" in raises(rtc.set, "heute")
    assert rtc.set((2026, 5, 1)) is True
    assert rtc.now() == (2026, 5, 1, 0, 0, 0)
    fake_machine._I2CBase.devices[0x68].fail = True
    assert "antwortet nicht" in raises(rtc.now)
    assert "fehlgeschlagen" in raises(rtc.set, 2026, 5, 1, 1, 0)
    assert rtc.lost_power()


# ================================================================ Tasten
def test_set_with_buttons(clk):
    chip = fake_machine.attach_rtc("DS3231", (2026, 12, 3, 14, 30, 0))
    rtc.init()
    clk.keys(lambda: shown.append(clk.screen()),
             "up", "right",                    # Tag 04 -> Monat
             "down", "ok",                     # Monat 11 -> Jahr
             "ok",                             # Jahr bleibt -> Stunde
             "up", "up", "ok",                 # 16 Uhr -> Minute
             "down", "ok")                     # 29 Minuten, speichern
    shown = []
    assert rtc.set_with_buttons() is True
    assert shown[0][0].startswith("UHR STELLEN")
    assert shown[0][1] == "DO 03.12.2026 14:30 "
    assert shown[0][2] == "   ^^               "
    assert chip.current() == datetime.datetime(2026, 11, 4, 16, 29, 0)


def test_set_with_buttons_wraps_and_cancel(clk):
    chip = fake_machine.attach_rtc("DS3231", (2026, 1, 31, 23, 59, 0))
    rtc.init()
    clk.keys("right", "down", "left", "left")    # Februar -> Tag wird 28, dann abbrechen
    assert rtc.set_with_buttons() is False
    assert chip.current().month == 1
    clk.keys("right", "right", "right", "up", "right", "up", "ok")
    rtc.set_with_buttons()
    assert chip.current() == datetime.datetime(2026, 1, 31, 0, 0, 0)


@pytest.mark.lcd(16, 2)
def test_set_with_buttons_16x2(clk):
    fake_machine.attach_rtc("PCF8563", (2026, 12, 3, 9, 5, 0))
    rtc.init()
    shown = []
    clk.keys("right", "right", "right", lambda: shown.append(clk.screen()), "left", "left",
             "left", "left")
    rtc.set_with_buttons()
    assert shown[0] == ["03.12.2026 09:05", "           ^^   "]


# ================================================================ Internet
def test_sync_ntp(clk, monkeypatch):
    chip = fake_machine.attach_rtc("DS3231", (2026, 1, 1, 0, 0, 0))
    rtc.init()
    utc = datetime.datetime(2026, 7, 10, 10, 0, 0, tzinfo=datetime.timezone.utc)
    mod = types.ModuleType("ntptime")
    mod.time = lambda: int(utc.timestamp())
    monkeypatch.setitem(sys.modules, "ntptime", mod)
    assert rtc.sync_ntp() is True
    assert chip.current() == datetime.datetime(2026, 7, 10, 11, 0, 0)    # MEZ im Modul
    assert rtc.now() == (2026, 7, 10, 12, 0, 0)                          # Sommerzeit
    mod.time = lambda: (_ for _ in ()).throw(OSError("kein Netz"))
    assert "WLAN verbunden" in raises(rtc.sync_ntp)


def test_clock_widget_uses_system_time(clk):
    fake_machine.attach_rtc("DS3231")
    rtc.init()
    lcdlib.clock(0, 0)
    assert ":" in clk.screen()[0]


# ================================================================ Einfache Befehle
def test_simple_commands_auto_init(clk):
    chip = fake_machine.attach_rtc("DS3231", (2026, 12, 3, 14, 30, 5))
    assert not rtc.is_ready()
    h = rtc.geth()                       # sucht das Modul selbst
    m = rtc.getm()
    s = rtc.gets()
    assert (h, m, s) == (14, 30, 5) and rtc.chip() == "DS3231"
    assert rtc.seth(9) is True
    assert rtc.setm(15) is True
    assert rtc.sets(0) is True
    assert chip.current() == datetime.datetime(2026, 12, 3, 9, 15, 0)
    assert (rtc.geth(), rtc.getm(), rtc.gets()) == (9, 15, 0)
    clk.clock.t += 61000
    assert (rtc.geth(), rtc.getm(), rtc.gets()) == (9, 16, 1)


def test_simple_commands_summer_time(clk):
    chip = fake_machine.attach_rtc("DS3231", (2026, 7, 1, 11, 0, 0))   # Normalzeit
    assert rtc.geth() == 12                                            # Wanduhr
    rtc.seth(20)
    assert chip.current().hour == 19
    assert rtc.geth() == 20


def test_simple_commands_new_module(clk):
    chip = fake_machine.attach_rtc("DS1307", lost_power=True)
    rtc.seth(7)
    rtc.setm(45)
    assert (rtc.geth(), rtc.getm()) == (7, 45)
    assert chip.running and not rtc.lost_power()


def test_simple_commands_errors(clk):
    fake_machine.attach_rtc("PCF8563")
    assert "0 bis 23" in raises(rtc.seth, 24)
    assert "0 bis 59" in raises(rtc.setm, 60)
    assert "0 bis 59" in raises(rtc.sets, -1)
    assert "als Zahl" in raises(rtc.seth, "zwei")
    rtc.deinit()
    fake_machine._I2CBase.devices.pop(0x51)
    assert "Kein Uhrzeitmodul" in raises(rtc.geth)
    assert rtc.geth() is None                       # ohne raise: None


def test_simple_commands_without_lcd(clk):
    lcdlib.deinit(clear=False)
    fake_machine.attach_rtc("DS3231", (2026, 12, 3, 8, 0, 0))
    assert rtc.geth() == 8
