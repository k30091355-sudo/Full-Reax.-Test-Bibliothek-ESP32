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

    def step(self):
        """Ein Durchlauf: Tasten lesen, Ereignisse verteilen, zeichnen."""
        self.buttons.update()
        while True:
            ev = self.buttons.event()
            if ev is None:
                break
            self.dispatch(ev[0], ev[1])
            self._cleanup()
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
        self.open(screen)
        self.running += 1
        try:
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
