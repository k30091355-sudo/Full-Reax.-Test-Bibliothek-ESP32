# Tests: UI-Elemente
import pytest

import lcdlib
from lcdlib import state


def test_message_disappears_after_time(rig):
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), ("wait", 3000))
    lcdlib.message("GESPEICHERT", 1.0)
    assert any("GESPEICHERT" in l for l in shots[0])
    assert rig.clock.t < 1000 + 3000         # vor Ende des Skripts beendet


def test_message_closes_on_key(rig):
    rig.keys("ok")
    assert lcdlib.message("HALLO", seconds=None) == "ok"


def test_alert_and_error(rig):
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "ok")
    lcdlib.error("SENSOR FEHLT")
    assert "FEHLER" in shots[0][0]
    assert any("SENSOR FEHLT" in l for l in shots[0])
    rig.keys("ok")
    lcdlib.alert("AKKU LEER")


def test_confirm_20x4(rig):
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "down", "ok")
    assert lcdlib.confirm("SPEICHERN?") is False
    assert shots[0][0].startswith("SPEICHERN?")
    assert shots[0][1].startswith("→ JA")
    assert shots[0][2].startswith("  NEIN")


@pytest.mark.lcd(16, 2)
def test_confirm_16x2(rig):
    shots = []
    rig.keys(lambda: shots.append(rig.screen()), "ok")
    assert lcdlib.input_yes_no("LÖSCHEN?") is True
    assert shots[0][1].startswith("→JA")


def test_toggle_selector_counter(rig):
    rig.keys("right", "ok")
    assert lcdlib.toggle("LICHT", False) is True
    rig.keys("right", "right", "ok")
    assert lcdlib.selector("MODUS", ["AUTO", "MANUELL", "AUS"]) == "AUS"
    shots = []
    rig.keys("up", "up", "right", lambda: shots.append(rig.screen()), "ok")
    assert lcdlib.counter("ANZAHL", 5, 0, 50) == 17
    assert "- 17 +" in shots[0][2]
    rig.keys("up", "up", "ok")
    assert lcdlib.counter("MAX", 9, 0, 10) == 10
    rig.keys("up", "ok")
    assert lcdlib.counter("T", 20.0, step=0.5, decimals=1, unit="°C") == 20.5


def test_progress_bar(rig):
    lcdlib.clear()
    lcdlib.progress(80, label="LADEN...", style="text")
    s = rig.screen()
    assert s[1].startswith("LADEN...")
    assert s[2] == "[#############---] 80%"[:20] or s[2].endswith("80%")
    lcdlib.progress(50, label="LADEN")
    assert rig.screen()[2].endswith(" 50%")
    codes = rig.emu.codes(2)
    assert codes.count(0xFF) >= 7
    p = lcdlib.Progress("KOPIEREN", 10)
    for _ in range(10):
        p.step()
    assert rig.screen()[2].endswith("100%")


def test_loading(rig):
    l = lcdlib.Loading("WARTE")
    rig.clock.t += 250
    assert l.update()
    l.done()
    assert "WARTE OK" in rig.screen()[1]
    lcdlib.loading("LADEN", 0.5)


def test_status_value_temperature_battery_icon(rig):
    lcdlib.status({"TEMP": "23°C", "WLAN": "OK"}, title="STATUS")
    s = rig.screen()
    assert s[0].strip() == "STATUS"
    assert s[1].startswith("TEMP") and s[1].endswith("23°C")
    lcdlib.value("SPANNUNG", 3.7, row=3, unit="V", decimals=2)
    assert rig.screen()[3].startswith("SPANNUNG: 3.70V")
    lcdlib.clear()
    lcdlib.temperature(21.456, 0, 0)
    assert rig.screen()[0].startswith("21.5°C")
    lcdlib.battery(100)
    assert rig.screen()[0][19] == "B"
    lcdlib.icon("heart", 5, 1)
    assert rig.screen()[1][5] == "♥"


def test_timer_and_countdown(rig):
    t = lcdlib.Timer()
    t.start()
    rig.clock.t += 75000
    assert t.text() == "01:15"
    t.stop()
    rig.clock.t += 5000
    assert t.text() == "01:15"
    c = lcdlib.Timer(countdown_s=10)
    c.start()
    rig.clock.t += 4000
    assert c.text() == "00:06"
    rig.clock.t += 7000
    assert c.finished()
    c.draw(0, 0, "REST")
    assert rig.screen()[0].startswith("REST 00:00")
    lcdlib.clock(0, 1)


def test_scroll_text(rig):
    st = lcdlib.ScrollText("DIES IST EIN SEHR LANGER LAUFTEXT", row=1, speed_ms=100)
    first = rig.screen()[1]
    rig.clock.t += 100
    st.update()
    assert rig.screen()[1] == first[1:] + rig.screen()[1][-1]
    lcdlib.scroll_text("KURZ", 0)


def test_widgets_on_16x2_do_not_crash():
    from tools import fake_machine
    fake_machine.reset()
    fake_machine.attach_lcd(16, 2)
    lcdlib.init(cols=16, rows=2)
    lcdlib.progress(30, label="X")
    lcdlib.status([("A", 1), ("B", 2), ("C", 3)])
    lcdlib.battery(50, show_percent=True)
