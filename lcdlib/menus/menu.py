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
        self.edit = None            # Inline-Wert: "toggle", "list" oder "range"
        self.data = None            # aktueller Inline-Wert
        self.opts = None            # Einstellungen des Inline-Werts
        self.on_change = None

    # ------------------------------------------- Inline-Werte (wie LcdMenu)
    def value_text(self):
        o = self.opts
        if self.edit == "toggle":
            return o["on"] if self.data else o["off"]
        if self.edit == "list":
            return str(o["options"][self.data])
        if self.edit == "range":
            v = self.data
            if o["decimals"] is not None:
                v = ("{:." + str(o["decimals"]) + "f}").format(v)
            return str(v) + o["unit"]
        return ""

    def step_value(self, step):
        """Inline-Wert um step ändern. True wenn geändert."""
        o = self.opts
        old = self.data
        if self.edit == "toggle":
            self.data = not self.data
        elif self.edit == "list":
            n = len(o["options"])
            i = self.data + step
            if o["wrap"]:
                i %= n
            self.data = max(0, min(n - 1, i))
        elif self.edit == "range":
            v = self.data + step * o["step"]
            if o["decimals"] is not None:
                v = round(v, o["decimals"])
            if o["min"] is not None and v < o["min"]:
                v = o["max"] if (o["wrap"] and o["max"] is not None) else o["min"]
            if o["max"] is not None and v > o["max"]:
                v = o["min"] if (o["wrap"] and o["min"] is not None) else o["max"]
            self.data = v
        if self.data != old:
            if self.on_change:
                self.on_change(self.get())
            return True
        return False

    def get(self):
        if self.edit == "list":
            return self.opts["options"][self.data]
        return self.data

    def status_text(self):
        if self.edit:
            return self.value_text()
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
    def __init__(self, title="", items=None, mode="scroll", show_title=None,
                 cursor="arrow", wrap=True, back_item="Zurück", align="left",
                 refresh_ms=0, scroll_marks=True, exit_on_left=False, **extra):
        Screen.__init__(self)
        # Zurück=False (auch ZURÜCK=, zurück=, back=): kein Zurück-Eintrag,
        # ← geht auch nicht zurück. Zurück="Abbrechen": eigener Text.
        self.allow_back = True
        for key in extra:
            if key not in ("Zurück", "ZURÜCK", "zurück", "back"):
                raise TypeError("Menu(): unbekannte Einstellung '{}'".format(key))
            v = extra[key]
            if v is False or v is None:
                back_item = None
                self.allow_back = False
            elif v is not True:
                back_item = str(v)
        self.title = title
        self.items = []
        self.index = 0
        self.top = 0
        self.mode = mode                # "scroll" oder "page"
        self.show_title = show_title    # None = automatisch (an, wenn Titel angegeben)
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

    # ------------------------------------- Werte direkt im Menü ändern
    def add_toggle(self, name, value=False, on_change=None, on="AN", off="AUS"):
        """Schalter im Menü: OK, ← oder → wechselt AN/AUS.
        menu.get_value(name) liefert True/False."""
        it = self.add(name)
        it.edit, it.data, it.on_change = "toggle", bool(value), on_change
        it.opts = {"on": on, "off": off}
        return it

    def add_list(self, name, options, value=None, on_change=None, wrap=True):
        """Auswahlliste im Menü: ←/→ (oder OK) blättert durch options.
        value: Startwert (Element von options) oder None = erstes."""
        if not options:
            return report("add_list: options darf nicht leer sein.\n"
                          "Beispiel: menu.add_list(\"Modus\", [\"AN\", \"AUS\"])")
        options = list(options)
        i = options.index(value) if value in options else 0
        it = self.add(name)
        it.edit, it.data, it.on_change = "list", i, on_change
        it.opts = {"options": options, "wrap": wrap}
        return it

    def add_range(self, name, value=0, min_value=None, max_value=None, step=1, unit="",
                  on_change=None, decimals=None, wrap=False):
        """Zahl im Menü: ←/→ ändert um step (Halten = schnell),
        OK öffnet den großen Zähler-Dialog."""
        if min_value is not None and max_value is not None and min_value > max_value:
            return report("add_range: min_value ist größer als max_value.\n"
                          "Beispiel: menu.add_range(\"Zahl\", 5, min_value=0, max_value=10)")
        if min_value is not None and value < min_value:
            value = min_value
        if max_value is not None and value > max_value:
            value = max_value
        it = self.add(name)
        it.edit, it.data, it.on_change = "range", value, on_change
        it.opts = {"min": min_value, "max": max_value, "step": step, "unit": unit,
                   "decimals": decimals, "wrap": wrap}
        return it

    def get_value(self, key):
        """Aktueller Inline-Wert (Schalter/Liste/Zahl) eines Menüpunkts."""
        it = self.get(key)
        if it is None or not it.edit:
            return report("Menüpunkt '{}' hat keinen Wert.\nNur add_toggle/add_list/add_range "
                          "haben Werte. Name richtig geschrieben?".format(key))
        return it.get()

    def set_value(self, key, value):
        it = self.get(key)
        if it is None or not it.edit:
            return report("Menüpunkt '{}' hat keinen Wert.\nNur add_toggle/add_list/add_range "
                          "haben Werte. Name richtig geschrieben?".format(key))
        if it.edit == "list":
            if value not in it.opts["options"]:
                return report("'{}' ist keine Option von '{}'.\nMöglich: {}".format(
                    value, key, ", ".join(str(o) for o in it.opts["options"])))
            it.data = it.opts["options"].index(value)
        elif it.edit == "toggle":
            it.data = bool(value)
        else:
            it.data = value
        self.refresh()
        return True

    def values(self):
        """Alle Inline-Werte als Liste von (Name, Wert)."""
        return [(it.name, it.get()) for it in self.items if it.edit]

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

    def _not_found(self, key):
        names = ", ".join(str(it.name) for it in self.items[:8])
        return "Menüpunkt '{}' nicht gefunden.\nVorhanden: {}".format(key, names or "keine")

    def remove(self, key):
        """Menüpunkt (Name oder Nummer) entfernen."""
        i = self._find(key)
        if i < 0:
            return report(self._not_found(key))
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
            return report(self._not_found(key))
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

    def set_show_title(self, on):
        """Überschrift zeigen (True), weglassen (False) oder automatisch
        (None: an, wenn ein Titel angegeben ist). Ohne Überschrift zeigt
        schon die erste Zeile Menüpunkte."""
        self.show_title = on if on is None else bool(on)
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
            title = True                # Überschrift nur, wenn angegeben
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
        cur = self.get_selected()
        if cur is not None and cur.edit and cur.enabled:
            if name in ("left", "right"):
                return cur.step_value(-1 if name == "left" else 1)
            if name == "ok" and kind == "press":
                return self._edit_ok(cur)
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

    def _edit_ok(self, it):
        self._fire("select", it)
        if it.edit == "range":
            from ..ui.widgets import counter
            o = it.opts
            v = counter(it.name, it.data, o["min"], o["max"], o["step"], o["unit"],
                        decimals=o["decimals"])
            if v is not None and v != it.data:
                it.data = v
                if it.on_change:
                    it.on_change(v)
            return True
        return it.step_value(1)

    def _go_back(self):
        if (self._show_back and self.allow_back) or self.exit_on_left:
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
            # Taste, die nach der Funktion noch gedrückt ist (z. B. der
            # Reaktions-Knopf aus einer eigenen Pin-Schleife, der zugleich
            # Menütaste ist), startet den Punkt nicht gleich noch einmal
            btn = getattr(self.nav, "buttons", None)
            if btn is not None:
                btn.ignore_held()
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
