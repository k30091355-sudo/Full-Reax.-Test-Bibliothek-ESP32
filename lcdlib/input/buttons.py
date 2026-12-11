# lcdlib/input/buttons.py
# Zentrale Tastenverwaltung für die fünf Bedientasten (und beliebige weitere).
#
# - Entprellung: Eine Taste gilt erst als gedrückt, wenn das Signal
#   'debounce_ms' lang stabil ist. So überspringt ein Druck nie mehrere
#   Menüpunkte.
# - Ereignisse: "press" (gedrückt), "release" (losgelassen),
#   "hold" (einmal nach hold_ms gehalten), "repeat" (wiederholt beim Halten)
# - Standard: Ein Schritt passiert erst beim LOSLASSEN der Taste
#   ("press" wird beim Loslassen gemeldet, direkt vor "release"). Halten
#   scrollt dann nicht weiter. Mit step_on_release(False) reagiert alles
#   wieder sofort beim Drücken (mit Wiederholung beim Halten).
# - Alle Module (Menüs, Tastaturen, Formulare, Seiten) nutzen DIESE
#   eine Tastenverwaltung. Es gibt keine zweite.
#
# Die Tasten werden abgefragt (Polling), wenn update() aufgerufen wird.
# Die UI-Module tun das automatisch. In eigenen Schleifen: lcdlib.update()
# oder lcdlib.buttons_update().

from ..utils import timing
from ..core.errors import LCDError, report

PRESS = "press"
RELEASE = "release"
HOLD = "hold"
REPEAT = "repeat"

NAMES = ("up", "down", "left", "right", "ok")


class Button:
    def __init__(self, name, pin, pull="up", active_low=None):
        self.name = name
        self.pin_number = pin
        if active_low is None:
            active_low = (pull != "down")
        self.active_low = active_low
        self.pin = self._make_pin(pin, pull)
        now = timing.ticks_ms()
        self.raw = False
        self.raw_since = now
        self.down = False          # entprellter Zustand
        self.down_since = now
        self.hold_sent = False
        self.next_repeat = 0
        # Merker für Abfragen wie button_pressed()
        self.f_pressed = False
        self.f_released = False
        self.f_repeat = False
        self.f_hold = False
        self.simulated = False
        self.ignore = False        # gedrückt gehalten, als eine Ansicht aufging

    def _make_pin(self, num, pull):
        if num is None:
            return None
        from machine import Pin
        mode_pull = None
        if pull == "up":
            mode_pull = Pin.PULL_UP
        elif pull == "down":
            mode_pull = Pin.PULL_DOWN
        try:
            if mode_pull is None:
                return Pin(num, Pin.IN)
            return Pin(num, Pin.IN, mode_pull)
        except Exception:
            # GPIO 34-39 haben auf dem ESP32 keine internen Widerstände
            print("Hinweis: GPIO {} hat keinen internen Pull-Widerstand.\n"
                  "Externen Widerstand (10k) verwenden.".format(num))
            return Pin(num, Pin.IN)

    def read(self):
        """Aktueller (nicht entprellter) Zustand: True = gedrückt."""
        if self.simulated:
            return True
        if self.pin is None:
            return False
        v = self.pin.value()
        return (v == 0) if self.active_low else (v == 1)


class Buttons:
    def __init__(self):
        self.buttons = {}
        self.queue = []
        self.max_queue = 16
        self.debounce_ms = 30
        self.hold_ms = 700
        self.repeat_delay_ms = 450
        self.repeat_rate_ms = 140
        self.repeat_enabled = True
        self.on_release = True      # Schritt erst beim Loslassen
        self.last = None            # letztes Ereignis (name, art)
        self.waiting = False        # True während wait() läuft
        self.hooks = []             # Funktionen f(now), nach jedem update()
        self.on_event = None        # Funktion f(name, art), bei jedem Ereignis

    # ------------------------------------------------------ Einrichtung
    def setup(self, up=None, down=None, left=None, right=None, ok=None,
              pull="up", active_low=None, **extra):
        """Die fünf Tasten (GPIO-Nummern) festlegen. Weitere Tasten können
        als Schlüsselwort angegeben werden, z. B. back=14."""
        self.buttons = {}
        pins = {"up": up, "down": down, "left": left, "right": right, "ok": ok}
        pins.update(extra)
        used = {}
        for name in pins:
            p = pins[name]
            if p is None:
                continue
            if p in used:
                raise LCDError("GPIO {} ist doppelt belegt ({} und {}).\nJede Taste braucht einen eigenen Pin.".format(
                    p, used[p], name))
            used[p] = name
            self.buttons[name] = Button(name, p, pull, active_low)
        self.queue = []

    def add(self, name, pin, pull="up", active_low=None):
        """Weitere Taste hinzufügen."""
        self.buttons[name] = Button(name, pin, pull, active_low)

    def set_debounce(self, ms):
        self.debounce_ms = max(0, int(ms))

    def set_repeat(self, delay_ms=None, rate_ms=None, enabled=True, hold_ms=None):
        """Tastenwiederholung beim Halten einstellen."""
        if delay_ms is not None:
            self.repeat_delay_ms = int(delay_ms)
        if rate_ms is not None:
            self.repeat_rate_ms = max(20, int(rate_ms))
        if hold_ms is not None:
            self.hold_ms = int(hold_ms)
        self.repeat_enabled = bool(enabled)

    def step_on_release(self, on=True):
        """True: Tastendruck zählt erst beim Loslassen (keine Wiederholung
        beim Halten). False: sofort beim Drücken (mit Wiederholung)."""
        self.on_release = bool(on)

    # -------------------------------------------------------- Abfrage
    def _emit(self, b, kind):
        if kind == PRESS:
            b.f_pressed = True
        elif kind == RELEASE:
            b.f_released = True
        elif kind == REPEAT:
            b.f_repeat = True
        elif kind == HOLD:
            b.f_hold = True
        self.last = (b.name, kind)
        if len(self.queue) >= self.max_queue:
            self.queue.pop(0)           # ältestes Ereignis verwerfen
        self.queue.append((b.name, kind))
        if self.on_event is not None:
            self.on_event(b.name, kind)     # z. B. Tastenklick

    def update(self):
        """Alle Tasten einlesen und Ereignisse erzeugen."""
        now = timing.ticks_ms()
        for name in self.buttons:
            b = self.buttons[name]
            raw = b.read()
            if raw != b.raw:
                b.raw = raw
                b.raw_since = now
            if raw != b.down and timing.ticks_diff(now, b.raw_since) >= self.debounce_ms:
                b.down = raw
                b.down_since = now
                if b.ignore:
                    if not raw:
                        b.ignore = False    # losgelassen: ab jetzt wieder normal
                    continue
                if raw:
                    b.hold_sent = False
                    b.next_repeat = self.repeat_delay_ms
                    if not self.on_release:
                        self._emit(b, PRESS)
                else:
                    if self.on_release:
                        self._emit(b, PRESS)    # Schritt beim Loslassen
                    self._emit(b, RELEASE)
            elif b.down and not b.ignore:
                held = timing.ticks_diff(now, b.down_since)
                if not b.hold_sent and held >= self.hold_ms:
                    b.hold_sent = True
                    self._emit(b, HOLD)
                if (self.repeat_enabled and not self.on_release
                        and held >= b.next_repeat):
                    b.next_repeat = held + self.repeat_rate_ms
                    self._emit(b, REPEAT)
        for h in self.hooks:        # z. B. Melodie im Hintergrund weiterspielen
            h(now)

    def event(self):
        """Nächstes Ereignis (name, art) aus der Warteschlange oder None.
        Das Ereignis ist damit verbraucht: button_pressed() & Co. melden es
        danach nicht noch einmal (z. B. ← im Menü und danach eine eigene
        Schleife in einer Menüfunktion, die auf ← reagiert)."""
        if not self.queue:
            return None
        name, kind = self.queue.pop(0)
        b = self.buttons.get(name)
        if b is not None:
            if kind == PRESS:
                b.f_pressed = False
            elif kind == RELEASE:
                b.f_released = False
            elif kind == REPEAT:
                b.f_repeat = False
            elif kind == HOLD:
                b.f_hold = False
        return name, kind

    def ignore_held(self):
        """Tasten, die JETZT gedrückt sind, bis zum Loslassen ignorieren.
        Wird beim Öffnen einer Ansicht aufgerufen: Wer z. B. in einer eigenen
        Schleife mit OK reagiert und noch hält, löst im nächsten Fenster
        nicht sofort etwas aus."""
        now = timing.ticks_ms()
        for name in self.buttons:
            b = self.buttons[name]
            if b.pin is not None and b.read():
                b.raw = b.down = True
                b.raw_since = b.down_since = now
                b.ignore = True

    def clear(self):
        """Warteschlange und Merker löschen."""
        self.queue = []
        for name in self.buttons:
            b = self.buttons[name]
            b.f_pressed = b.f_released = b.f_repeat = b.f_hold = False

    def _get(self, name):
        b = self.buttons.get(name)
        if b is None:
            report("Taste '{}' ist nicht definiert. Erst lcdlib.buttons(...) aufrufen.".format(name))
        return b

    def _drop(self, name, kinds):
        """Ein mit button_pressed() & Co. abgefragtes Ereignis auch aus der
        Warteschlange nehmen – sonst führt ein Menü es später noch einmal aus
        (z. B. OK in einer eigenen Schleife innerhalb einer Menüfunktion)."""
        q = self.queue
        for i in range(len(q)):
            if q[i][0] == name and q[i][1] in kinds:
                q.pop(i)
                return

    def pressed(self, name):
        """True, wenn die Taste seit der letzten Abfrage gedrückt wurde."""
        self.update()
        b = self._get(name)
        if b and b.f_pressed:
            b.f_pressed = False
            self._drop(name, (PRESS,))
            return True
        return False

    def released(self, name):
        self.update()
        b = self._get(name)
        if b and b.f_released:
            b.f_released = False
            self._drop(name, (RELEASE,))
            return True
        return False

    def held(self, name, ms=None):
        """True, solange die Taste gedrückt ist (optional mindestens ms)."""
        self.update()
        b = self._get(name)
        if not b or not b.down:
            return False
        if ms is None:
            return True
        return timing.ticks_diff(timing.ticks_ms(), b.down_since) >= ms

    def repeat(self, name):
        """True bei jeder automatischen Wiederholung (und beim ersten Druck)."""
        self.update()
        b = self._get(name)
        if b and (b.f_repeat or b.f_pressed):
            b.f_repeat = False
            b.f_pressed = False
            self._drop(name, (PRESS, REPEAT))
            return True
        return False

    def get(self):
        """Name der zuletzt gedrückten Taste (oder None) und Ereignis löschen."""
        self.update()
        while self.queue:
            name, kind = self.queue.pop(0)
            if kind == PRESS:
                b = self.buttons.get(name)
                if b:
                    b.f_pressed = False
                return name
        return None

    def wait(self, names=None, timeout_ms=None):
        """Warten, bis eine Taste gedrückt wird. Gibt den Namen zurück
        (oder None nach timeout_ms)."""
        start = timing.ticks_ms()
        self.update()
        self.clear()                    # nur NEUE Tastendrücke zählen
        self.ignore_held()
        self.waiting = True
        try:
            return self._wait(names, timeout_ms, start)
        finally:
            self.waiting = False

    def _wait(self, names, timeout_ms, start):
        while True:
            self.update()
            while self.queue:
                name, kind = self.queue.pop(0)
                if kind == PRESS and (names is None or name in names):
                    b = self.buttons.get(name)
                    if b:
                        b.f_pressed = False
                    return name
            if timeout_ms is not None and timing.ticks_diff(timing.ticks_ms(), start) >= timeout_ms:
                return None
            timing.sleep_ms(10)

    # ------------------------------------------------------ Simulation
    def inject(self, name, kind=PRESS):
        """Tastendruck simulieren (Tests, Fernsteuerung über REPL/WLAN)."""
        b = self.buttons.get(name)
        if b is None:
            b = Button(name, None)
            self.buttons[name] = b
        self._emit(b, kind)

    def is_configured(self):
        return bool(self.buttons)
