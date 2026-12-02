# lcdlib/menus/menu.py
# Auswahlmenüs mit beliebig vielen Einträgen und Untermenüs.
#
#   menu = lcdlib.Menu("HAUPTMENÜ")
#   menu.add("EINSTELLUNGEN", settings_menu)   # Untermenü
#   menu.add("SENSOREN", show_sensors)         # Funktion
#   menu.run()
#
# Bedienung:  ↑/↓ Auswahl   OK/→ öffnen   ← zurück
# Im Seiten-Modus: ←/→ wechseln die Seite.

from .screen import Screen, EXIT
from ..utils.text import pad_right, center, truncate
from ..core.errors import report
from .. import state
from ..utils import timing

ARROW = 0x7E        # → aus dem LCD-ROM


class MenuItem:
    def __init__(self, name, target=None, symbol=None, status=None, enabled=True,
                 stay=False, value=None):
        self.name = name
        self.target = target        # Funktion, Menu, Page/Screen oder None
        self.symbol = symbol        # Zeichen oder Glyphenname (z. B. "heart")
        self.status = status        # Text oder Funktion, rechts angezeigt
        self.enabled = enabled
        self.stay = stay            # True: Funktion ausführen und im Menü bleiben
        self.value = value if value is not None else name

    def status_text(self):
        s = self.status
        if callable(s):
            try:
                s = s()
            except Exception as e:
                s = "ERR"
                print("Menüstatus-Fehler:", e)
        if s is None:
            return ""
        if s is True:
            return "AN"
        if s is False:
            return "AUS"
        return str(s)


class Menu(Screen):
    def __init__(self, title="MENÜ", items=None, mode="scroll", show_title=None,
                 cursor="arrow", wrap=True, back_item="ZURÜCK", align="left",
                 refresh_ms=0, scroll_marks=True, exit_on_left=False):
        Screen.__init__(self)
        self.title = title
        self.items = []
        self.index = 0
        self.top = 0
        self.mode = mode                # "scroll" oder "page"
        self.show_title = show_title    # None = automatisch (an bei ≥ 4 Zeilen)
        self.cursor_style = cursor      # "arrow", "block", "custom:<zeichen>"
        self.wrap = wrap                # am Ende wieder oben anfangen
        self.back_item = back_item      # Text des Zurück-Eintrags (None = keiner)
        self.align = align              # "left" oder "center"
        self.refresh_ms = refresh_ms    # automatisch neu zeichnen (z. B. Live-Werte)
        self.scroll_marks = scroll_marks
        self.exit_on_left = exit_on_left
        self._last_refresh = 0
        self._show_back = False
        self.events = {}
        if items:
            for it in items:
                if isinstance(it, (tuple, list)):
                    self.add(*it)
                else:
                    self.add(it)

    # -------------------------------------------------- Einträge
    def add(self, name, target=None, symbol=None, status=None, enabled=True,
            stay=False, value=None, at=None):
        """Menüpunkt hinzufügen.
        target: Funktion, Untermenü (Menu), Seite (Page) oder None
                (None = run() gibt den Namen/Wert zurück)."""
        item = MenuItem(name, target, symbol, status, enabled, stay, value)
        if at is None:
            self.items.append(item)
        else:
            self.items.insert(at, item)
        self.refresh()
        return item

    def _find(self, key):
        if isinstance(key, int):
            if 0 <= key < len(self.items):
                return key
            return -1
        for i in range(len(self.items)):
            if self.items[i].name == key:
                return i
        return -1

    def get(self, key):
        i = self._find(key)
        return self.items[i] if i >= 0 else None

    def remove(self, key):
        """Menüpunkt (Name oder Nummer) entfernen."""
        i = self._find(key)
        if i < 0:
            return report("Menüpunkt '{}' nicht gefunden.".format(key))
        self.items.pop(i)
        if self.index >= len(self._entries()):
            self.index = max(0, len(self._entries()) - 1)
        self.refresh()
        return True

    def clear(self):
        self.items = []
        self.index = 0
        self.top = 0
        self.refresh()

    def rename(self, key, new_name):
        it = self.get(key)
        if it is None:
            return report("Menüpunkt '{}' nicht gefunden.".format(key))
        if it.value == it.name:
            it.value = new_name
        it.name = new_name
        self.refresh()
        return True

    def enable(self, key, on=True):
        """Menüpunkt aktivieren/deaktivieren (deaktivierte werden übersprungen)."""
        it = self.get(key)
        if it:
            it.enabled = on
            self.refresh()

    def disable(self, key):
        self.enable(key, False)

    def set_status(self, key, status):
        it = self.get(key)
        if it:
            it.status = status
            self.refresh()

    def set_symbol(self, key, symbol):
        it = self.get(key)
        if it:
            it.symbol = symbol
            self.refresh()

    def set_title(self, title):
        self.title = title
        self.refresh()

    def set_mode(self, mode):
        """"scroll" (Liste scrollt) oder "page" (Seiten mit ←/→)."""
        if mode not in ("scroll", "page"):
            return report('Menümodus muss "scroll" oder "page" sein.')
        self.mode = mode
        self.refresh()

    def set_cursor(self, key):
        """Auswahl auf einen Menüpunkt setzen (Name oder Nummer)."""
        entries = self._entries()
        for i in range(len(entries)):
            e = entries[i]
            if e.name == key or (isinstance(key, int) and i == key):
                self.index = i
                self.refresh()
                return True
        return False

    def get_selected(self):
        entries = self._entries()
        return entries[self.index] if entries else None

    def on_event(self, event, func):
        """Ereignis: "select", "enter", "back", "change", "page_change"."""
        self.events[event] = func
        return self

    def _fire(self, event, *args):
        f = self.events.get(event)
        if f:
            f(*args)

    # -------------------------------------------------- Anzeige-Logik
    def _entries(self):
        if self._show_back and self.back_item:
            return self.items + [MenuItem(self.back_item, "__back__")]
        return self.items

    def _layout(self, lcd):
        title = self.show_title
        if title is None:
            title = lcd.rows >= 4
        if not self.title:
            title = False
        first = 1 if title else 0
        return title, first, lcd.rows - first

    def visible_count(self):
        lcd = state.require_lcd()
        return self._layout(lcd)[2]

    def page(self):
        n = self.visible_count()
        return self.index // n

    def pages(self):
        n = self.visible_count()
        return max(1, (len(self._entries()) + n - 1) // n)

    def _symbol_cell(self, sym, lcd):
        if sym is None:
            return None
        if isinstance(sym, int):
            return sym
        if len(sym) == 1:
            return lcd.charset.cell(sym)
        return sym

    def draw(self, lcd):
        r = lcd.renderer
        title, first, n = self._layout(lcd)
        entries = self._entries()
        cols = lcd.cols
        if self.mode == "page":
            self.top = (self.index // n) * n
        else:
            if self.index < self.top:
                self.top = self.index
            elif self.index >= self.top + n:
                self.top = self.index - n + 1
            self.top = max(0, min(self.top, max(0, len(entries) - n)))
        if title:
            t = self.title
            if self.mode == "page" and len(entries) > n:
                info = " {}/{}".format(self.index // n + 1, (len(entries) + n - 1) // n)
                r.text(0, 0, truncate(t, cols - len(info)))
                r.text(cols - len(info), 0, info)
            else:
                r.text(0, 0, center(truncate(t, cols), cols))
        if not entries:
            r.text(0, first, pad_right("(LEER)", cols))
            return
        for line in range(n):
            i = self.top + line
            y = first + line
            if i >= len(entries):
                break
            it = entries[i]
            x = 1
            selected = (i == self.index)
            if selected:
                if self.cursor_style == "arrow":
                    r.put(0, y, ARROW)
                elif self.cursor_style.startswith("custom:"):
                    r.put(0, y, self._symbol_cell(self.cursor_style[7:], lcd))
                else:   # "block": blinkender Blockcursor
                    r.cursor_x, r.cursor_y = 0, y
                    r.cursor_blink = True
            sym = self._symbol_cell(it.symbol, lcd)
            if sym is not None:
                r.put(1, y, sym)
                x = 2
            status = it.status_text()
            width = cols - x - (len(status) + 1 if status else 0)
            if self.scroll_marks and self.mode == "scroll":
                width -= 1
            name = it.name if it.enabled else "(" + it.name + ")"
            name = truncate(name, max(1, width))
            if self.align == "center":
                r.text(x, y, center(name, max(1, width)))
            else:
                r.text(x, y, name)
            if status:
                sx = cols - len(status) - (1 if (self.scroll_marks and self.mode == "scroll") else 0)
                r.text(sx, y, status)
        if self.scroll_marks and self.mode == "scroll" and len(entries) > n:
            if self.top > 0:
                r.put(cols - 1, first, "up")
            if self.top + n < len(entries):
                r.put(cols - 1, first + n - 1, "down")

    # -------------------------------------------------- Bedienung
    def _move(self, step):
        entries = self._entries()
        if not entries:
            return False
        i = self.index
        for _ in range(len(entries)):
            i += step
            if i < 0 or i >= len(entries):
                if not self.wrap:
                    return False
                i %= len(entries)
            if entries[i].enabled:
                break
        if i != self.index:
            old_page = self.page()
            self.index = i
            self._fire("change", i, entries[i])
            if self.page() != old_page and self.mode == "page":
                self._fire("page_change", self.page())
            return True
        return False

    def _page_step(self, step):
        n = self.visible_count()
        entries = self._entries()
        pages = (len(entries) + n - 1) // n
        if pages <= 1:
            return False
        p = (self.index // n + step) % pages
        i = p * n
        # ersten aktiven Eintrag der Seite wählen
        while i < len(entries) and not entries[i].enabled and i < (p + 1) * n - 1:
            i += 1
        self.index = min(i, len(entries) - 1)
        self._fire("page_change", p)
        return True

    def handle(self, name, kind):
        if name == "up":
            return self._move(-1)
        if name == "down":
            return self._move(1)
        if name == "left":
            if self.mode == "page":
                return self._page_step(-1)
            return self._go_back()
        if name == "right":
            if self.mode == "page":
                return self._page_step(1)
            if kind == "press":
                return self.select()
            return False
        if name == "ok" and kind == "press":
            return self.select()
        return False

    def _go_back(self):
        if self._show_back or self.exit_on_left:
            self._fire("back", self)
            self.close(None)
            return True
        return False

    def select(self):
        """Ausgewählten Menüpunkt ausführen."""
        entries = self._entries()
        if not entries:
            return False
        it = entries[self.index]
        if not it.enabled:
            return False
        if it.target == "__back__":
            return self._go_back()
        self._fire("select", it)
        t = it.target
        if t is None:
            self.close(it.value)
            return True
        if isinstance(t, Screen):
            self.nav.open(t)
            return True
        if callable(t):
            res = t()
            if res == EXIT:
                self.close(it.value)
            elif res is not None and not it.stay and isinstance(res, Screen):
                self.nav.open(res)
            self.nav.dirty = True
            return True
        return False

    def tick(self, now):
        if self.refresh_ms and timing.ticks_diff(now, self._last_refresh) >= self.refresh_ms:
            self._last_refresh = now
            return True
        return False

    def on_open(self):
        self._show_back = self.nav.depth_of(self) > 0
        entries = self._entries()
        if self.index >= len(entries):
            self.index = 0
        if entries and not entries[self.index].enabled:
            self._move(1)
        self._fire("enter", self)

    # -------------------------------------------------- Steuerung
    def run(self):
        """Menü anzeigen und bedienen. Kehrt zurück, wenn das Menü
        geschlossen wird; gibt den Wert des gewählten Eintrags zurück, wenn
        dieser keine Funktion hat."""
        nav = state.require_nav()
        return nav.run(self)

    def open(self):
        """Menü öffnen ohne zu warten (innerhalb eines laufenden Programms)."""
        nav = state.require_nav()
        if nav.running:
            nav.open(self)
            return None
        return nav.run(self)

    def back(self):
        """Menü schließen und zum vorherigen zurückkehren."""
        self._fire("back", self)
        self.close(None)
        if self.nav:
            self.nav.dirty = True

    def refresh(self):
        if self.nav:
            self.nav.dirty = True
