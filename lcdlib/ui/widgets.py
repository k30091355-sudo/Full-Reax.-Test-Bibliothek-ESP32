# lcdlib/ui/widgets.py
# Kleine UI-Elemente: Meldungen, Dialoge, Fortschritt, Laden, Zähler,
# Ein/Aus, Auswahl, Status, Werte, Batterie, Timer, Lauftext.
#
# Interaktive Elemente (confirm, toggle, selector, counter, alert ...)
# warten auf die Bedienung und geben das Ergebnis zurück.
# Anzeige-Elemente (progress, status, value, battery ...) zeichnen sofort
# und kehren direkt zurück -> für eigene Programmschleifen geeignet.

from ..menus.screen import Screen
from ..utils.text import center, truncate, wrap, pad_right
from ..utils import timing
from .. import state
from ..core.errors import report

ARROW_R = 0x7E
ARROW_L = 0x7F
BLOCK = 0xFF


# =============================================================== Meldungen
class MessageScreen(Screen):
    """Meldung, die nach 'seconds' oder per Tastendruck verschwindet."""

    def __init__(self, text, title=None, seconds=2.0, any_key=True):
        Screen.__init__(self)
        self.text = str(text)
        self.title = title
        self.seconds = seconds
        self.any_key = any_key
        self.start = 0

    def on_open(self):
        self.start = timing.ticks_ms()

    def draw(self, lcd):
        r = lcd.renderer
        y = 0
        rows = lcd.rows
        if self.title:
            r.text(0, 0, center(truncate(self.title, lcd.cols), lcd.cols))
            y = 1
        lines = wrap(self.text, lcd.cols)[: rows - y]
        # vertikal zentrieren
        y += max(0, (rows - y - len(lines)) // 2)
        for line in lines:
            r.text(0, y, center(line, lcd.cols))
            y += 1

    def handle(self, name, kind):
        if kind == "press" and (self.any_key or name == "ok"):
            self.close(name)
            return True
        return False

    def tick(self, now):
        if self.seconds and timing.ticks_diff(now, self.start) >= int(self.seconds * 1000):
            self.close(None)
            return True
        return False


def message(text, seconds=2.0, title=None):
    """Kurze Nachricht anzeigen. seconds=None: warten bis Tastendruck."""
    if seconds is not None and not isinstance(seconds, (int, float)):
        return report("message(): seconds muss eine Zahl sein, nicht {!r}.\n"
                      "Titel so angeben: message(text, title=...)".format(seconds))
    return state.require_nav().run(MessageScreen(text, title, seconds))


def alert(text, title="WARNUNG", seconds=None):
    """Warnmeldung (wartet standardmäßig auf einen Tastendruck)."""
    nav = state.require_nav()
    state.notify("warnung")
    return nav.run(MessageScreen(text, "! " + title + " !", seconds))


def error(text, title="FEHLER", seconds=None):
    """Fehlermeldung (wartet standardmäßig auf einen Tastendruck)."""
    nav = state.require_nav()
    state.notify("fehler")
    return nav.run(MessageScreen(text, "X " + title + " X", seconds))


# =============================================================== Ja/Nein
class ConfirmScreen(Screen):
    """Frage mit JA/NEIN – oder mit nur einer Taste (no=None), z. B.
    "Bist du bereit?  → WEITER". Langer Text wird umgebrochen; passt er
    nicht auf das LCD, blättern ↑/↓ (Pfeile rechts zeigen „mehr“)."""

    def __init__(self, question, yes="JA", no="NEIN", default=True, info=None,
                 center=False):
        Screen.__init__(self)
        self.title = question
        self.center = center        # Text und Knopf zentriert
        self.yes = yes
        self.no = no
        self.value = bool(default) if no is not None else True
        self.info = info or []      # zusätzliche Zeilen (z. B. Zusammenfassung)
        self.info_top = 0

    def _two(self):
        return self.no is not None

    def _x(self, line, width):
        return max(0, (width - len(line)) // 2) if self.center else 0

    def _layout(self, lcd):
        """"vertical": Frage oben, Tasten untereinander darunter.
        "bottom": Tasten in der untersten Zeile, Text darüber blättert."""
        if self.info or lcd.rows < 3:
            return "bottom"
        need = len(wrap(self.title, lcd.cols)) + (2 if self._two() else 1)
        return "vertical" if need <= lcd.rows else "bottom"

    def _scroll(self, lcd):
        """(Zeilen, sichtbare Zeilen) des blätterbaren Textbereichs."""
        cols = lcd.cols
        if lcd.rows >= 3 and self.info:
            return list(self.info), lcd.rows - 2        # Titel steht fest oben
        area = lcd.rows - 1
        lines = wrap(self.title, cols)
        if lcd.rows < 3:
            lines = lines + list(self.info)
        if len(lines) > area:
            lines = wrap(self.title, cols - 1)          # Platz für ↑/↓
            if lcd.rows < 3:
                lines = lines + list(self.info)
        return lines, area

    def draw(self, lcd):
        r = lcd.renderer
        cols = lcd.cols
        two = self._two()
        if self._layout(lcd) == "vertical":
            q = wrap(self.title, cols)
            for i, line in enumerate(q):
                r.text(self._x(line, cols), i, line)
            y = len(q)
            if not two and self.center:
                label = truncate(self.yes, cols - 2)
                x = (cols - len(label) - 2) // 2
                r.put(x, y, ARROW_R)
                r.text(x + 2, y, label)
                return
            r.put(0, y, ARROW_R if (self.value or not two) else 0x20)
            r.text(2, y, truncate(self.yes, cols - 2))
            if two:
                r.put(0, y + 1, ARROW_R if not self.value else 0x20)
                r.text(2, y + 1, truncate(self.no, cols - 2))
            return
        # Tasten in der untersten Zeile
        y = lcd.rows - 1
        if two:
            half = cols // 2
            r.put(0, y, ARROW_R if self.value else 0x20)
            r.text(1, y, truncate(self.yes, half - 1))
            r.put(half, y, ARROW_R if not self.value else 0x20)
            r.text(half + 1, y, truncate(self.no, half - 1))
        else:
            label = truncate(self.yes, cols - 2)
            x = (cols - len(label) - 2) // 2 if self.center else 0
            r.put(x, y, ARROW_R)
            r.text(x + 2, y, label)
        # Text darüber
        top = 0
        if lcd.rows >= 3 and self.info:
            r.text(0, 0, truncate(self.title, cols))
            top = 1
        lines, area = self._scroll(lcd)
        more = len(lines) > area
        k = min(self.info_top, max(0, len(lines) - 1))
        for i in range(area):
            j = k + i
            if j < len(lines):
                w = cols - (1 if more else 0)
                t = truncate(lines[j], w)
                r.text(self._x(t, w), top + i, t)
        if more:
            if k > 0:
                r.put(cols - 1, top, "up")
            if k + area < len(lines):
                r.put(cols - 1, top + area - 1, "down")

    def handle(self, name, kind):
        two = self._two()
        lcd = self.nav.lcd if self.nav is not None else state.lcd
        if name in ("left", "right"):
            if two:
                self.value = not self.value
                return True
            return False
        if name in ("up", "down"):
            if self._layout(lcd) == "bottom":
                lines, area = self._scroll(lcd)
                limit = max(0, len(lines) - area)
                if limit or self.info:
                    step = -1 if name == "up" else 1
                    top = max(0, min(self.info_top + step, limit))
                    changed = top != self.info_top
                    self.info_top = top
                    return changed
            if two:
                self.value = not self.value
                return True
            return False
        if name == "ok" and kind == "press":
            self.close(self.value if two else True)
            return True
        return False


def confirm(question, yes="JA", no="NEIN", default=True, center=False):
    """Ja/Nein-Frage. Gibt True (ja) oder False (nein) zurück.
    no=None: nur eine Taste (wie info()). center=True: Frage zentriert."""
    return state.require_nav().run(ConfirmScreen(question, yes, no, default, center=center))


def info(text, button="WEITER", center=False):
    """Text mit nur einer Taste, z. B. „Bist du bereit?  → WEITER“.
    Wartet, bis OK gedrückt wird, und gibt True zurück.
    center=True: Text und Taste zentriert."""
    return state.require_nav().run(ConfirmScreen(text, button, None, center=center))


def input_yes_no(question, default=True):
    return confirm(question, default=default)


# =============================================================== Toggle
class ToggleScreen(Screen):
    def __init__(self, title, value=False, on="AN", off="AUS"):
        Screen.__init__(self)
        self.title = title
        self.value = bool(value)
        self.on_text = on
        self.off_text = off

    def draw(self, lcd):
        r = lcd.renderer
        r.text(0, 0, truncate(self.title, lcd.cols))
        y = 1 if lcd.rows < 4 else 2
        text = "[" + (self.on_text if self.value else self.off_text) + "]"
        r.text(0, y, center(text, lcd.cols))

    def handle(self, name, kind):
        if name in ("up", "down", "left", "right"):
            self.value = not self.value
            return True
        if name == "ok" and kind == "press":
            self.close(self.value)
            return True
        return False


def toggle(title, value=False, on="AN", off="AUS"):
    """Ein/Aus-Auswahl. Gibt True/False zurück."""
    return state.require_nav().run(ToggleScreen(title, value, on, off))


# =============================================================== Selector
class SelectorScreen(Screen):
    def __init__(self, title, options, index=0):
        Screen.__init__(self)
        self.title = title
        self.options = list(options)
        self.index = index if 0 <= index < len(self.options) else 0

    def draw(self, lcd):
        r = lcd.renderer
        cols = lcd.cols
        r.text(0, 0, truncate(self.title, cols))
        y = 1 if lcd.rows < 4 else 2
        r.put(0, y, ARROW_L)
        r.text(1, y, center(truncate(str(self.options[self.index]), cols - 2), cols - 2))
        r.put(cols - 1, y, ARROW_R)
        if lcd.rows >= 4:
            r.text(0, 3, center("{}/{}".format(self.index + 1, len(self.options)), cols))

    def handle(self, name, kind):
        if name in ("left", "up"):
            self.index = (self.index - 1) % len(self.options)
            return True
        if name in ("right", "down"):
            self.index = (self.index + 1) % len(self.options)
            return True
        if name == "ok" and kind == "press":
            self.close(self.options[self.index])
            return True
        return False


def selector(title, options, value=None):
    """Auswahl aus mehreren Werten mit ←/→. Gibt den gewählten Wert zurück."""
    options = list(options)
    idx = options.index(value) if value in options else 0
    return state.require_nav().run(SelectorScreen(title, options, idx))


# =============================================================== Counter
class CounterScreen(Screen):
    def __init__(self, title, value=0, min_value=None, max_value=None, step=1,
                 big_step=None, unit="", decimals=None):
        Screen.__init__(self)
        self.title = title
        self.value = value
        self.min_value = min_value
        self.max_value = max_value
        self.step = step
        self.big_step = big_step if big_step is not None else step * 10
        self.unit = unit
        self.decimals = decimals

    def _clamp(self, v):
        if self.min_value is not None and v < self.min_value:
            v = self.min_value
        if self.max_value is not None and v > self.max_value:
            v = self.max_value
        return v

    def text(self):
        v = self.value
        if self.decimals is not None:
            v = ("{:." + str(self.decimals) + "f}").format(v)
        return str(v) + self.unit

    def draw(self, lcd):
        r = lcd.renderer
        cols = lcd.cols
        r.text(0, 0, truncate(self.title, cols))
        y = 1 if lcd.rows < 4 else 2
        r.text(0, y, center("- " + self.text() + " +", cols))
        if lcd.rows >= 4:
            # Hinweis "←→ ±10" mit ROM-Pfeilen
            hint = " +-{}".format(self.big_step)
            x = (cols - len(hint) - 2) // 2
            r.put(x, 3, ARROW_L)
            r.put(x + 1, 3, ARROW_R)
            r.text(x + 2, 3, hint)

    def handle(self, name, kind):
        delta = {"up": self.step, "down": -self.step,
                 "right": self.big_step, "left": -self.big_step}.get(name)
        if delta is not None:
            v = self._clamp(self.value + delta)
            if isinstance(v, float):
                v = round(v, 6)
            if v != self.value:
                self.value = v
                return True
            return False
        if name == "ok" and kind == "press":
            self.close(self.value)
            return True
        return False


def counter(title, value=0, min_value=None, max_value=None, step=1, unit="",
            big_step=None, decimals=None):
    """Zahl mit ↑/↓ (±step) und ←/→ (±big_step) einstellen. OK übernimmt."""
    return state.require_nav().run(CounterScreen(title, value, min_value, max_value,
                                                 step, big_step, unit, decimals))


# =============================================================== Fortschritt
def _bar_cells(width, fraction):
    """Zellen für einen Balken: volle Blöcke + ein Teilblock."""
    fraction = max(0.0, min(1.0, fraction))
    total = int(fraction * width * 5 + 0.5)
    cells = []
    for _ in range(width):
        if total >= 5:
            cells.append(BLOCK)
            total -= 5
        elif total > 0:
            cells.append("bar" + str(total))
            total = 0
        else:
            cells.append(0x20)
    return cells


def progress(value, max_value=100, label=None, row=None, style="bar", show_percent=True):
    """Fortschrittsbalken zeichnen (kehrt sofort zurück).
    style="bar": feiner Balken mit eigenen Zeichen
    style="text": [########--] 80%"""
    lcd = state.require_lcd()
    r = lcd.renderer
    cols = lcd.cols
    frac = 0 if not max_value else float(value) / max_value
    pct = int(max(0, min(1, frac)) * 100 + 0.5)
    if row is None:
        row = 1 if lcd.rows <= 2 else 2
        if label is None and lcd.rows <= 2:
            row = 0
    if label is not None and row > 0:
        r.text(0, row - 1, pad_right(truncate(str(label), cols), cols))
    p = (" {}%".format(pct)) if show_percent else ""
    if style == "text":
        w = cols - 2 - len(p)
        filled = int(max(0, min(1, frac)) * w + 0.5)
        r.text(0, row, "[" + "#" * filled + "-" * (w - filled) + "]" + p)
    else:
        w = cols - len(p)
        x = 0
        for c in _bar_cells(w, frac):
            r.put(x, row, c)
            x += 1
        r.text(x, row, p)
    lcd._flush()
    return pct


class Progress:
    """Fortschrittsbalken für längere Abläufe:
        p = lcdlib.Progress("LADEN...", 50)
        for i in range(50): p.update(i + 1)"""

    def __init__(self, label=None, max_value=100, style="bar", row=None):
        self.label = label
        self.max_value = max_value
        self.style = style
        self.row = row
        self.value = 0
        lcd = state.require_lcd()
        lcd.clear()
        self.update(0)

    def update(self, value, label=None):
        if label is not None:
            self.label = label
        self.value = value
        return progress(value, self.max_value, self.label, self.row, self.style)

    def step(self, n=1):
        return self.update(self.value + n)


# =============================================================== Laden
SPINNER = ("|", "/", "-", "\\")


class Loading:
    """Ladeanzeige: l = lcdlib.Loading("LADEN"); in der Schleife l.update()"""

    def __init__(self, text="LADEN", row=None, interval_ms=200):
        self.text = text
        self.interval_ms = interval_ms
        self.frame = 0
        self.last = timing.ticks_ms() - interval_ms
        lcd = state.require_lcd()
        self.row = row if row is not None else (lcd.rows - 1) // 2
        lcd.clear()
        self.update()

    def update(self):
        """Animation weiterschalten (nur wenn das Intervall vorbei ist)."""
        now = timing.ticks_ms()
        if timing.ticks_diff(now, self.last) < self.interval_ms:
            return False
        self.last = now
        lcd = state.lcd
        dots = "." * (self.frame % 4)
        spin = SPINNER[self.frame % 4]
        line = pad_right(self.text + dots, lcd.cols - 2) + " " + spin
        lcd.renderer.text(0, self.row, line)
        lcd._flush()
        self.frame += 1
        return True

    def done(self, text=None):
        lcd = state.lcd
        lcd.renderer.text(0, self.row, pad_right(text or (self.text + " OK"), lcd.cols))
        lcd._flush()


def loading(text="LADEN", seconds=2.0):
    """Ladeanimation für 'seconds' Sekunden anzeigen (blockierend)."""
    l = Loading(text)
    start = timing.ticks_ms()
    while timing.ticks_diff(timing.ticks_ms(), start) < int(seconds * 1000):
        l.update()
        timing.sleep_ms(20)
    return True


# =============================================================== Anzeigen
def value(label, val, row=0, unit="", decimals=None, align="left"):
    """Eine Zeile "LABEL: wert einheit" schreiben."""
    lcd = state.require_lcd()
    if decimals is not None and isinstance(val, (int, float)):
        val = ("{:." + str(decimals) + "f}").format(val)
    text = "{}: {}{}".format(label, val, unit)
    return lcd.print_line(row, text, align)


def status(items, title=None):
    """Mehrere Werte anzeigen. items: dict oder Liste von (label, wert).
    Beispiel: lcdlib.status({"TEMP": "23°C", "WLAN": "OK"})"""
    lcd = state.require_lcd()
    if isinstance(items, dict):
        items = [(k, items[k]) for k in items]
    lcd.hold()
    y = 0
    if title:
        lcd.print_line(0, title, "center")
        y = 1
    for label, val in items:
        if y >= lcd.rows:
            break
        label = str(label)
        val = str(val)
        space = lcd.cols - len(val)
        lcd.renderer.text(0, y, pad_right(truncate(label, max(0, space - 1)), space) + val)
        y += 1
    while y < lcd.rows:
        lcd.renderer.clear_row(y)
        y += 1
    lcd.release()


def temperature(t, x=0, y=0, unit="C", decimals=1, label=None):
    """Temperatur mit Grad-Zeichen anzeigen, z. B. "23.5°C"."""
    lcd = state.require_lcd()
    s = ("{:." + str(decimals) + "f}").format(t) + "°" + unit
    if label:
        s = label + " " + s
    return lcd.print_at(x, y, s)


def battery(level, x=None, y=0, show_percent=False):
    """Batteriesymbol (0..100 %) an Position x, y (Standard: oben rechts)."""
    lcd = state.require_lcd()
    level = max(0, min(100, int(level)))
    stage = (level * 5 + 50) // 100
    text = ""
    if show_percent:
        text = "{}%".format(level)
    if x is None:
        x = lcd.cols - 1 - len(text)
    lcd.renderer.put(x, y, "bat" + str(stage))
    if text:
        lcd.renderer.text(x + 1, y, text)
    lcd._flush()


def icon(name, x, y):
    """Eingebautes Symbol zeichnen: heart, bell, lock, check, wifi, thermo,
    up, down, bat0..bat5, bar1..bar4, ..."""
    return state.require_lcd().write_glyph(name, x, y)


# =============================================================== Timer/Uhr
class Timer:
    """Stoppuhr/Countdown.
        t = lcdlib.Timer(); t.start(); ... t.draw(0, 1)  -> "00:12"
        t = lcdlib.Timer(countdown_s=60)  -> zählt rückwärts"""

    def __init__(self, countdown_s=None):
        self.countdown_ms = int(countdown_s * 1000) if countdown_s else None
        self.elapsed = 0
        self.started = None

    def start(self):
        if self.started is None:
            self.started = timing.ticks_ms()

    def stop(self):
        if self.started is not None:
            self.elapsed += timing.ticks_diff(timing.ticks_ms(), self.started)
            self.started = None

    def reset(self):
        self.elapsed = 0
        self.started = timing.ticks_ms() if self.started is not None else None

    def elapsed_ms(self):
        e = self.elapsed
        if self.started is not None:
            e += timing.ticks_diff(timing.ticks_ms(), self.started)
        return e

    def remaining_ms(self):
        if self.countdown_ms is None:
            return None
        return max(0, self.countdown_ms - self.elapsed_ms())

    def finished(self):
        return self.countdown_ms is not None and self.remaining_ms() == 0

    def text(self):
        ms = self.remaining_ms() if self.countdown_ms is not None else self.elapsed_ms()
        s = ms // 1000
        h = s // 3600
        m = (s // 60) % 60
        s = s % 60
        t = timing.two(m) + ":" + timing.two(s)
        return (str(h) + ":" + t) if h else t

    def draw(self, x=0, y=0, label=None):
        lcd = state.require_lcd()
        return lcd.print_at(x, y, (label + " " if label else "") + self.text())


def clock(x=0, y=0, seconds=True, date=False):
    """Aktuelle Uhrzeit (und optional Datum) anzeigen."""
    lcd = state.require_lcd()
    s = timing.time_str(None, seconds)
    if date:
        s = timing.date_str() + " " + s
    return lcd.print_at(x, y, s)


# =============================================================== Lauftext
class ScrollText:
    """Lauftext in einer Zeile (nicht blockierend):
        st = lcdlib.ScrollText("SEHR LANGER TEXT ...", row=1)
        while True: st.update()"""

    def __init__(self, text, row=0, x=0, width=None, speed_ms=300, gap=4):
        lcd = state.require_lcd()
        self.text = str(text)
        self.row = row
        self.x = x
        self.width = width or (lcd.cols - x)
        self.speed_ms = speed_ms
        self.gap = gap
        self.pos = 0
        self.loops = 0
        self.last = timing.ticks_ms() - speed_ms
        self.update()

    def set_text(self, text):
        self.text = str(text)
        self.pos = 0

    def update(self):
        now = timing.ticks_ms()
        if timing.ticks_diff(now, self.last) < self.speed_ms:
            return False
        self.last = now
        lcd = state.lcd
        if len(self.text) <= self.width:
            lcd.renderer.text(self.x, self.row, pad_right(self.text, self.width))
        else:
            loop = self.text + " " * self.gap
            s = (loop + loop)[self.pos: self.pos + self.width]
            lcd.renderer.text(self.x, self.row, s)
            self.pos += 1
            if self.pos >= len(loop):
                self.pos = 0
                self.loops += 1
        lcd._flush()
        return True


def scroll_text(text, row=0, loops=1, speed_ms=300):
    """Langen Text in einer Zeile durchlaufen lassen (blockierend)."""
    st = ScrollText(text, row, speed_ms=speed_ms)
    lcd = state.lcd
    if len(st.text) <= lcd.cols:
        return
    while st.loops < loops:
        st.update()
        timing.sleep_ms(10)


# =============================================================== Abspann
def credits(lines, speed=0.7, center_text=True, loops=1, skip=True):
    """Text von unten nach oben durchlaufen lassen (wie ein Abspann im Film).
        lcdlib.credits(["Reax-Test", "", "Danke!"], speed=0.5)
    lines: Liste von Zeilen oder ein Text ('\\n' = neue Zeile, zu lange
    Zeilen werden umgebrochen). speed: Sekunden pro Zeile.
    skip=True: ein Tastendruck bricht ab, gibt dann den Tastennamen zurück."""
    lcd = state.require_lcd()
    cols, rows = lcd.cols, lcd.rows
    if isinstance(lines, str):
        lines = [lines]
    rows_text = []
    for line in lines:
        rows_text.extend(wrap(line, cols) or [""])
    blank = [""] * rows
    seq = blank + rows_text + blank          # von unten rein, oben raus
    wait_ms = max(1, int(speed * 1000))
    for _ in range(max(1, loops)):
        for start in range(len(seq) - rows + 1):
            r = lcd.renderer
            for i in range(rows):
                t = seq[start + i]
                r.text(0, i, center(t, cols) if center_text else pad_right(t, cols))
            lcd._flush()
            if skip:
                name = state.buttons.wait(None, wait_ms)
                if name:
                    lcd.clear()
                    return name
            else:
                timing.sleep_ms(wait_ms)
    lcd.clear()
    return None
