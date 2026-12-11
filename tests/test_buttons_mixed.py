# Mischen von button_pressed()-Schleifen mit Menüs/wait_ok darf keine
# alten Tastendrücke weiterreichen.
import lcdlib
from lcdlib import state
from tools import fake_machine

PINS = dict(up=32, down=33, left=25, right=26, ok=27)


def press_real(rig, name, ms=80):
    """Echten Tastendruck am GPIO simulieren (gedrückt = 0)."""
    pin = PINS[name]
    fake_machine.Pin.set_level(pin, 0)
    for _ in range(ms // 10):
        rig.clock.t += 10
        state.buttons.update()
    fake_machine.Pin.set_level(pin, 1)
    for _ in range(6):
        rig.clock.t += 10
        state.buttons.update()


def test_old_presses_do_not_leak_into_menu(rig):
    # eigene Schleife fragt nur OK ab, Benutzer drückt vorher viele Tasten
    for name in ("down", "ok"):
        press_real(rig, name)
        lcdlib.button_pressed("ok")
    m = lcdlib.Menu("M")
    m.add("A")
    m.add("B")
    rig.keys("ok")
    assert m.run() == "A"          # nicht "B" durch alte Pfeiltasten


def test_ok_used_in_menu_is_not_seen_again_by_loop(rig):
    m = lcdlib.Menu("M")
    m.add("ENDE", lambda: lcdlib.EXIT)
    rig.keys("ok")
    m.run()
    assert lcdlib.button_pressed("ok") is False


def test_wait_ok_waits_for_new_press(rig):
    press_real(rig, "ok")          # alter Druck, nie abgefragt
    seen = []
    rig.keys(lambda: seen.append("vor dem Druck"), "ok")
    assert lcdlib.wait_ok() is not None
    assert seen == ["vor dem Druck"]


def test_queue_keeps_newest_events(rig):
    b = state.buttons
    for i in range(40):
        b.inject("up")
    b.inject("ok")
    assert len(b.queue) <= b.max_queue
    assert b.queue[-1] == ("ok", "press")


def test_menu_keys_not_seen_by_loop_inside_menu_function(rig):
    # ← im Menü (Wert verstellen), dann eigene Schleife in einer Menüfunktion:
    # das alte ← darf dort nicht als neuer Druck zählen
    seen = []

    def messen():
        seen.append(lcdlib.button_pressed("left"))
        return lcdlib.EXIT

    m = lcdlib.Menu("M")
    m.add("START", messen)
    m.add_range("ANZAHL", 10, 1, 20)
    rig.keys("down", "left", "left", "up", "ok")
    m.run()
    assert seen == [False]
    assert m.get_value("ANZAHL") == 8


def test_press_read_in_menu_function_is_not_repeated_by_menu(rig):
    # OK in einer eigenen Schleife (innerhalb einer Menüfunktion) gelesen:
    # zurück im Menü darf derselbe Druck nicht noch einmal auswählen
    runs = []

    def schleife():
        runs.append(1)
        state.buttons.inject("ok")              # Druck während der eigenen Schleife
        assert lcdlib.button_pressed("ok")
        start = rig.clock.t
        lcdlib.message("FERTIG", seconds=None)  # wartet auf einen NEUEN Druck
        runs.append(rig.clock.t - start)

    m = lcdlib.Menu("M")
    m.add("LOS", schleife)
    m.add("ENDE", lambda: lcdlib.EXIT)
    rig.keys("ok", ("wait", 500), "ok", "down", "ok")
    m.run()
    assert runs[0] == 1 and runs[1] >= 500      # Meldung blieb stehen
    assert len(runs) == 2                       # LOS nicht noch einmal


def test_released_and_repeat_also_consume(rig):
    state.buttons.inject("ok")
    assert lcdlib.button_pressed("ok") is True
    assert state.buttons.queue == []
    state.buttons.inject("ok", lcdlib.RELEASE)
    assert lcdlib.button_released("ok") is True and state.buttons.queue == []
    state.buttons.inject("up")
    assert lcdlib.button_repeat("up") is True and state.buttons.queue == []


def test_held_button_after_menu_function_does_not_restart_it(rig):
    # Reaktionstest: Menüpunkt startet eine Funktion mit eigener Pin-Schleife.
    # Der Reaktions-Knopf ist zugleich eine Menütaste (hier →) und ist beim
    # Zurückkehren ins Menü noch gedrückt -> darf den Punkt NICHT neu starten.
    calls = []

    def test():
        calls.append(1)
        fake_machine.Pin.set_level(PINS["right"], 0)     # gedrückt und gehalten

    m = lcdlib.Menu("M", Zurück=False)
    m.add("Test", test)
    m.add("Ende", lambda: lcdlib.EXIT)
    rig.keys("ok", ("wait", 300),
             lambda: fake_machine.Pin.set_level(PINS["right"], 1), ("wait", 100),
             "down", "ok")
    m.run()
    assert calls == [1]
