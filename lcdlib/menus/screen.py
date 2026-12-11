# lcdlib/menus/screen.py
# Grundlage aller interaktiven Ansichten (Menü, Tastatur, Seite, Dialog ...)
# und die zentrale Programmablaufsteuerung (Navigator).
#
# Der Navigator verwaltet einen Stapel geöffneter Ansichten:
#   open(screen)  -> neue Ansicht oben drauf (z. B. Untermenü)
#   back()        -> oberste Ansicht schließen, die vorherige erscheint wieder
#   run(screen)   -> Ansicht öffnen und warten, bis sie geschlossen wird;
#                    gibt das Ergebnis zurück (z. B. eingegebener Text)
#   step()        -> EIN Durchlauf ohne Warten (für eigene Hauptschleifen)

from ..utils import timing
from ..input.buttons import PRESS, REPEAT

EXIT = "__exit__"       # Rückgabewert einer Menüfunktion: Menü schließen


def _fehlerhilfe(e):
    """Fehler in einer eigenen Funktion (Menü, Taste, Seite …): sofort auf
    Deutsch erklären – auch ohne lcdlib.run(). Danach geht der Fehler ganz
    normal weiter (Thonny zeigt ihn wie immer darunter)."""
    from .. import state
    state.letzter = e
    if not state.fehlerhilfe or state.in_run or state.erklaert is e:
        return
    state.erklaert = e
    try:
        import gc
        gc.collect()
        from .. import hilfe
        hilfe.auto(e)
    except Exception:           # z. B. zu wenig RAM: dann nur Thonnys Meldung
        pass


class Screen:
    """Basisklasse. Eigene Ansichten überschreiben draw() und handle()."""

    title = ""
    repeat_keys = ("up", "down", "left", "right")   # reagieren auf Wiederholung

    def __init__(self):
        self.done = False
        self.result = None
        self.nav = None
        self.handlers = {}

    # Wird vom Navigator aufgerufen
    def draw(self, lcd):
        pass

    def handle(self, name, kind):
        """Tastenereignis verarbeiten. True = neu zeichnen."""
        return False

    def tick(self, now):
        """Regelmäßig aufgerufen. True = neu zeichnen."""
        return False

    def on_open(self):
        pass

    def on_close(self):
        pass

    def on(self, button, func):
        """Eigene Funktion für eine Taste festlegen (überschreibt Standard).
        Die Funktion bekommt keine Argumente."""
        self.handlers[button] = func
        return self

    def close(self, result=None):
        self.done = True
        self.result = result

    def refresh(self):
        if self.nav:
            self.nav.dirty = True


class Navigator:
    def __init__(self, lcd, buttons):
        self.lcd = lcd
        self.buttons = buttons
        self.stack = []
        self.dirty = True
        self.home = None
        self.pages = []           # Reihenfolge für next_page()/previous_page()
        self.global_handlers = {}
        self.loop_delay_ms = 10
        self.running = 0
        self.history = []          # Namen/Titel der geöffneten Ansichten
        # Energiesparen (wie LcdMenu/ArduinoMenu): nach idle_ms ohne Taste
        self.idle_ms = 0
        self.idle_action = "backlight"   # "backlight", "display" oder Funktion
        self.on_wake = None
        self.sleeping = False
        self._last_input = timing.ticks_ms()
        self._swallow = None             # Taste, die nur aufgeweckt hat
        self._bl_before = True

    # ------------------------------------------------------ Stapel
    def current(self):
        return self.stack[-1] if self.stack else None

    def depth_of(self, screen):
        return self.stack.index(screen) if screen in self.stack else -1

    def open(self, screen):
        """Ansicht öffnen (ohne zu warten)."""
        if screen in self.stack:
            # schon offen: alles darüber schließen
            while self.stack and self.stack[-1] is not screen:
                self._pop()
            self.dirty = True
            return screen
        screen.done = False
        screen.result = None
        screen.nav = self
        self.stack.append(screen)
        self.history.append(getattr(screen, "title", "") or screen.__class__.__name__)
        if len(self.history) > 20:
            self.history.pop(0)
        screen.on_open()
        self.dirty = True
        return screen

    def _pop(self):
        s = self.stack.pop()
        s.on_close()
        self.dirty = True
        return s

    def back(self):
        """Oberste Ansicht schließen (zurück). True wenn etwas geschlossen wurde."""
        cur = self.current()
        if cur is None:
            return False
        cur.close(cur.result)
        return True

    def replace(self, screen):
        """Oberste Ansicht durch eine andere ersetzen."""
        if self.stack:
            self._pop()
        return self.open(screen)

    # ------------------------------------------------------ Ablauf
    def draw(self):
        cur = self.current()
        if cur is None:
            return
        lcd = self.lcd
        lcd.hold()
        lcd.renderer.clear()
        lcd.renderer.cursor_visible = False
        lcd.renderer.cursor_blink = False
        try:
            cur.draw(lcd)
        finally:
            lcd._hold -= 1
        lcd.renderer.flush()
        self.dirty = False

    def dispatch(self, name, kind):
        """Ein Tastenereignis an die oberste Ansicht weitergeben."""
        cur = self.current()
        if kind not in (PRESS, REPEAT):
            if cur is not None and hasattr(cur, "handle_other"):
                if cur.handle_other(name, kind):
                    self.dirty = True
            return
        if cur is None:
            f = self.global_handlers.get(name)
            if f and kind == PRESS:
                f()
            return
        if kind == REPEAT and name not in cur.repeat_keys:
            return
        f = cur.handlers.get(name)
        if f is not None:
            # eigene Tastenfunktion (bei Richtungstasten auch beim Halten)
            r = f()
            if r == EXIT:
                cur.close()
            self.dirty = True
            return
        if cur.handle(name, kind):
            self.dirty = True
        elif kind == PRESS:
            g = self.global_handlers.get(name)
            if g:
                g()
                self.dirty = True

    # ------------------------------------------------------ Energiesparen
    def set_idle(self, seconds, action="backlight", on_wake=None):
        """Nach 'seconds' ohne Tastendruck: Licht aus ("backlight"), Display
        aus ("display") oder eigene Funktion. 0 = aus. Der erste Tastendruck
        weckt nur auf und wird nicht ausgeführt."""
        self.idle_ms = int(seconds * 1000)
        self.idle_action = action
        self.on_wake = on_wake
        self._last_input = timing.ticks_ms()
        if not self.idle_ms and self.sleeping:
            self.wake()

    def sleep(self):
        if self.sleeping:
            return
        self.sleeping = True
        a = self.idle_action
        if a == "backlight":
            self._bl_before = self.lcd.backlight()
            self.lcd.backlight_off()
        elif a == "display":
            self._bl_before = self.lcd.backlight()
            self.lcd.backlight_off()
            self.lcd.display_off()
        elif callable(a):
            a()

    def wake(self):
        if not self.sleeping:
            return
        self.sleeping = False
        self._last_input = timing.ticks_ms()
        a = self.idle_action
        if a in ("backlight", "display"):
            if a == "display":
                self.lcd.display_on()
            if self._bl_before:
                self.lcd.backlight_on()
        if self.on_wake:
            self.on_wake()

    def _filter(self, name, kind):
        """True = Ereignis normal ausführen."""
        if self._swallow == name:
            if kind != "press":            # Halten/Loslassen der Weck-Taste
                if kind == "release":
                    self._swallow = None
                return False
            self._swallow = None           # neuer Druck: normal behandeln
        self._last_input = timing.ticks_ms()
        if self.sleeping:
            if kind == "press":
                self._swallow = name
                self.wake()
            return False
        return True

    def step(self):
        """Ein Durchlauf: Tasten lesen, Ereignisse verteilen, zeichnen."""
        try:
            self._step()
        except Exception as e:
            _fehlerhilfe(e)
            raise

    def _step(self):
        self.buttons.update()
        while True:
            ev = self.buttons.event()
            if ev is None:
                break
            if self.idle_ms or self.sleeping or self._swallow:
                if not self._filter(ev[0], ev[1]):
                    continue
            self.dispatch(ev[0], ev[1])
            self._cleanup()
        if self.idle_ms and not self.sleeping and \
                timing.ticks_diff(timing.ticks_ms(), self._last_input) >= self.idle_ms:
            self.sleep()
        cur = self.current()
        if cur is not None and cur.tick(timing.ticks_ms()):
            self.dirty = True
        self._cleanup()
        if self.dirty and self.stack:
            self.draw()

    def _cleanup(self):
        # Geschlossene Ansichten vom Stapel nehmen (auch tiefer liegende)
        changed = False
        while self.stack and self.stack[-1].done:
            self._pop()
            changed = True
        if changed:
            self.dirty = True

    def run(self, screen, clear_after=True):
        """Ansicht öffnen und blockierend laufen lassen, bis sie geschlossen
        wird. Gibt screen.result zurück.
        clear_after=False: Display danach nicht leeren (z. B. zwischen
        Formularschritten, damit nichts flackert)."""
        base = len(self.stack)
        r = self.lcd.renderer
        saved = (r.cursor_visible, r.cursor_blink)
        outer = self.running == 0
        if outer:
            # alte Tastendrücke (z. B. aus einer eigenen Schleife mit
            # button_pressed()) dürfen nicht in die Ansicht gelangen
            self.buttons.update()
            self.buttons.clear()
        # Eine Taste, die beim Öffnen noch gedrückt ist (z. B. OK aus einer
        # eigenen Reaktions-Schleife), löst hier erst nach erneutem Drücken aus
        self.buttons.ignore_held()
        self.running += 1
        try:
            self.open(screen)
            if self.dirty:
                self.draw()
            # läuft, bis alles oberhalb von 'base' geschlossen ist
            # (die Ansicht kann z. B. mit next_page() ersetzt werden)
            while len(self.stack) > base:
                self.step()
                if len(self.stack) <= base:
                    break
                timing.sleep_ms(self.loop_delay_ms)
        finally:
            self.running -= 1
            if outer:
                # in der Ansicht benutzte Tasten nicht erneut melden
                self.buttons.clear()
            # Falls die Ansicht noch offen ist (z. B. Ausnahme): schließen
            while len(self.stack) > base:
                self._pop()
            self.dirty = True
            if self.stack:
                self.draw()
            elif clear_after:
                # Zurück zur normalen LCD-Programmierung: leeres Display,
                # Cursor-Einstellungen wie vorher.
                r.cursor_visible, r.cursor_blink = saved
                self.lcd.renderer.clear()
                self.lcd.x = 0
                self.lcd.y = 0
                self.lcd.flush()
        return screen.result
