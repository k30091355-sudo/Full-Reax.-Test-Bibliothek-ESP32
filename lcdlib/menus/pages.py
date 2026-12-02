# lcdlib/menus/pages.py
# Seiten: vollständige LCD-Ansichten mit eigenem Inhalt und eigenen Tasten.
#
#   def zeige_temperatur(lcd):
#       lcdlib.print_at(0, 1, "23 GRAD")
#
#   seite = lcdlib.Page("TEMPERATUR", draw=zeige_temperatur, refresh_ms=1000)
#   seite.on("ok", messen)          # eigene Funktion für OK
#   lcdlib.open_page(seite)
#
# Standard: ← schließt die Seite (zurück). Alle Tasten können mit on()
# überschrieben werden. In draw() kann man ganz normal lcdlib.print_at(...)
# usw. verwenden – die Ausgabe wird flackerfrei übertragen.

from .screen import Screen
from ..utils.text import center, truncate
from ..utils import timing
from .. import state


class Page(Screen):
    # Ohne set_pages(): next_page() blättert durch die zuletzt erzeugten
    # Seiten. Begrenzt, damit dynamisch erzeugte Seiten keinen RAM fressen.
    _all = []
    MAX_AUTO = 16

    def __init__(self, title="", draw=None, refresh_ms=0, show_title=True,
                 lines=None, on_open=None, on_close=None, back_on_left=True):
        Screen.__init__(self)
        self.title = title
        self.draw_func = draw
        self.refresh_ms = refresh_ms
        self.show_title = show_title
        self.texts = []
        self.on_open_func = on_open
        self.on_close_func = on_close
        self.back_on_left = back_on_left
        self._last = 0
        if lines:
            for i in range(len(lines)):
                self.add_text(0, i + (1 if (show_title and title) else 0), lines[i])
        Page._all.append(self)
        if len(Page._all) > Page.MAX_AUTO:
            Page._all.pop(0)

    def add_text(self, x, y, text):
        """Feste oder veränderliche Anzeige hinzufügen.
        text kann ein Text oder eine Funktion sein (wird bei jedem Zeichnen
        aufgerufen, z. B. lambda: "TEMP: {}".format(t))."""
        self.texts.append((x, y, text))
        self.refresh()
        return self

    def clear_texts(self):
        self.texts = []
        self.refresh()

    def set_title(self, title):
        self.title = title
        self.refresh()

    def draw(self, lcd):
        r = lcd.renderer
        if self.show_title and self.title:
            r.text(0, 0, center(truncate(self.title, lcd.cols), lcd.cols))
        for x, y, t in self.texts:
            if callable(t):
                try:
                    t = t()
                except Exception as e:
                    t = "FEHLER"
                    print("Seiten-Text-Fehler:", e)
            r.text(x, y, str(t))
        if self.draw_func:
            lcd.x, lcd.y = 0, (1 if (self.show_title and self.title) else 0)
            self.draw_func(lcd)

    def handle(self, name, kind):
        if name == "left" and kind == "press" and self.back_on_left:
            self.close()
            return True
        return False

    def tick(self, now):
        if self.refresh_ms and timing.ticks_diff(now, self._last) >= self.refresh_ms:
            self._last = now
            return True
        return False

    def on_open(self):
        self._last = timing.ticks_ms()
        if self.on_open_func:
            self.on_open_func()

    def on_close(self):
        if self.on_close_func:
            self.on_close_func()

    def run(self):
        return state.require_nav().run(self)


# ---------------------------------------------------------------- Navigation
def open_page(screen):
    """Seite/Menü öffnen. Läuft bereits ein Programm (Menü, Seite), wird die
    Seite oben auf den Verlauf gelegt. Sonst startet sie und blockiert, bis
    sie geschlossen wird."""
    nav = state.require_nav()
    if nav.running:
        nav.open(screen)
        return None
    return nav.run(screen)


def back():
    """Zurück zur vorherigen Seite / zum vorherigen Menü."""
    nav = state.require_nav()
    return nav.back()


def get_current_page():
    nav = state.nav
    return nav.current() if nav else None


def refresh_page():
    if state.nav:
        state.nav.dirty = True


def set_home_page(screen):
    """Startseite für lcdlib.start() und go_home() festlegen."""
    state.require_nav().home = screen


def go_home():
    """Alles schließen bis zur Startseite."""
    nav = state.require_nav()
    if nav.home is not None and nav.home in nav.stack:
        nav.open(nav.home)        # schließt alles darüber
    elif nav.stack:
        for s in nav.stack[1:]:
            s.close()


def _neighbor(step):
    nav = state.require_nav()
    pages = nav.pages or Page._all
    if not pages:
        return None
    cur = nav.current()
    i = pages.index(cur) if cur in pages else -1
    target = pages[(i + step) % len(pages)]
    if nav.running and cur is not None:
        nav.replace(target)
        return None
    return nav.run(target)


def set_pages(pages):
    """Reihenfolge der Seiten für next_page()/previous_page() festlegen."""
    state.require_nav().pages = list(pages)


def next_page():
    return _neighbor(1)


def previous_page():
    return _neighbor(-1)


def close_page():
    cur = get_current_page()
    if cur:
        cur.close()


def start(home=None):
    """Programm mit Startseite/Hauptmenü starten (läuft dauerhaft).
    Wird die Startseite geschlossen, öffnet sie sich wieder."""
    nav = state.require_nav()
    home = home or nav.home
    if home is None:
        from ..core.errors import LCDError
        raise LCDError("Keine Startseite. lcdlib.start(menu) oder set_home_page(...).")
    nav.home = home
    while True:
        nav.run(home)
