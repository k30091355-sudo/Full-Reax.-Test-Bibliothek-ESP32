# lcdlib/core/renderer.py
# Flackerfreie Anzeige: Die Bibliothek zeichnet zuerst in einen Puffer
# (ein Abbild des Displays im Speicher). flush() vergleicht den Puffer mit
# dem, was bereits auf dem LCD steht, und überträgt NUR geänderte Zeichen.
#
# Außerdem verwaltet der Renderer die 8 Speicherplätze für eigene Zeichen
# automatisch: Werden mehr als 8 verschiedene eigene Zeichen gleichzeitig
# benötigt, bekommen die übrigen ein Ersatzzeichen (siehe glyphs.FALLBACK).

from . import glyphs

SPACE = 0x20


class Renderer:
    def __init__(self, driver, cols, rows, charset):
        self.driver = driver
        self.cols = cols
        self.rows = rows
        self.charset = charset
        self.buf = [[SPACE] * cols for _ in range(rows)]      # gewünschter Inhalt
        self.shadow = [[None] * cols for _ in range(rows)]    # tatsächlich gesendete Codes
        self.slots = [None] * 8        # Glyphenname je Speicherplatz
        self.pinned = [None] * 8       # vom Benutzer mit create_char() belegt (Muster)
        # Hardwarecursor
        self.cursor_x = 0
        self.cursor_y = 0
        self.cursor_visible = False
        self.cursor_blink = False
        self.display_on = True
        self.writes = 0                # Statistik: übertragene Zeichen

    # ------------------------------------------------------------- Puffer
    def clear(self):
        for row in self.buf:
            for i in range(self.cols):
                row[i] = SPACE

    def clear_row(self, y, x=0, width=None):
        if 0 <= y < self.rows:
            end = self.cols if width is None else min(self.cols, x + width)
            row = self.buf[y]
            for i in range(max(0, x), end):
                row[i] = SPACE

    def put(self, x, y, cell):
        if 0 <= x < self.cols and 0 <= y < self.rows:
            self.buf[y][x] = cell

    def get(self, x, y):
        return self.buf[y][x]

    def text(self, x, y, s):
        """Text ab (x, y) in den Puffer schreiben, am Rand abgeschnitten.
        Gibt die Anzahl geschriebener Zellen zurück."""
        if not (0 <= y < self.rows):
            return 0
        n = 0
        row = self.buf[y]
        cell = self.charset.cell
        for ch in s:
            if x >= self.cols:
                break
            if x >= 0:
                row[x] = cell(ch)
                n += 1
            x += 1
        return n

    def invalidate(self):
        """Alles beim nächsten flush() neu übertragen."""
        for row in self.shadow:
            for i in range(self.cols):
                row[i] = None

    def _invalidate_code(self, code):
        for row in self.shadow:
            for i in range(self.cols):
                if row[i] == code:
                    row[i] = None

    # ------------------------------------------------- eigene Zeichen
    def pin_slot(self, slot, glyph):
        """Speicherplatz fest für ein Benutzerzeichen reservieren."""
        self.pinned[slot] = glyph
        self.slots[slot] = None
        self.driver.set_cgram(slot, glyph)
        self._invalidate_code(slot)

    def unpin_slot(self, slot):
        self.pinned[slot] = None
        self.slots[slot] = None
        self._invalidate_code(slot)

    def _allocate(self):
        """Speicherplätze für alle benötigten Glyphen vergeben.
        Gibt {name: code} zurück."""
        needed = []
        for row in self.buf:
            for c in row:
                if isinstance(c, str) and c not in needed:
                    needed.append(c)
        codes = {}
        # Plätze freigeben, deren Glyphe nicht mehr gebraucht wird
        for s in range(8):
            name = self.slots[s]
            if name is not None and name not in needed:
                self.slots[s] = None
            elif name is not None:
                codes[name] = s
        for name in needed:
            if name in codes:
                continue
            pattern = glyphs.get(name)
            slot = None
            if pattern is not None:
                for s in range(8):
                    if self.slots[s] is None and self.pinned[s] is None:
                        slot = s
                        break
            if slot is None:
                codes[name] = self._fallback(name)
                continue
            self.slots[slot] = name
            self.driver.set_cgram(slot, pattern)
            # Zellen, die diesen Platz noch mit altem Inhalt zeigen, neu senden
            self._invalidate_code(slot)
            codes[name] = slot
        return codes

    def _fallback(self, name):
        if name.startswith("inv:"):
            base = name[4:]
            if len(base) == 1:
                c = self.charset.cell(base)
                return c if isinstance(c, int) else glyphs.FALLBACK.get(base, 0x3F)
            return glyphs.FALLBACK.get(base, 0xFF)
        return glyphs.FALLBACK.get(name, 0x3F)

    def restore_slots(self):
        """Nach einem Neustart des Controllers: CGRAM wiederherstellen."""
        for s in range(8):
            self.slots[s] = None
            if self.pinned[s] is not None:
                self.driver.set_cgram(s, self.pinned[s])
        self.invalidate()

    # ------------------------------------------------------------ flush
    def flush(self):
        """Geänderte Zeichen zum LCD übertragen."""
        codes = self._allocate()
        drv = self.driver
        for y in range(self.rows):
            row = self.buf[y]
            sh = self.shadow[y]
            x = 0
            while x < self.cols:
                c = row[x]
                code = codes[c] if isinstance(c, str) else c
                if sh[x] == code:
                    x += 1
                    continue
                # Zusammenhängenden Bereich geänderter Zeichen sammeln
                start = x
                data = bytearray()
                while x < self.cols:
                    c = row[x]
                    code = codes[c] if isinstance(c, str) else c
                    if sh[x] == code:
                        break
                    data.append(code & 0xFF)
                    sh[x] = code
                    x += 1
                drv.set_pos(start, y)
                drv.write_data(bytes(data))
                self.writes += len(data)
        self.apply_cursor()

    def apply_cursor(self):
        drv = self.driver
        drv.display_control(self.display_on, self.cursor_visible, self.cursor_blink)
        if self.cursor_visible or self.cursor_blink:
            x = min(max(self.cursor_x, 0), self.cols - 1)
            y = min(max(self.cursor_y, 0), self.rows - 1)
            drv.set_pos(x, y)

    # ------------------------------------------------- Hilfen für Tests
    def snapshot(self):
        """Pufferinhalt als Textzeilen (eigene Zeichen als '#')."""
        out = []
        for row in self.buf:
            s = ""
            for c in row:
                if isinstance(c, str):
                    if c.startswith("inv:"):
                        s += "#"
                    elif len(c) == 1:
                        s += c
                    else:
                        s += "@"
                else:
                    s += chr(c) if 0x20 <= c < 0x7F else "?"
            out.append(s)
        return out
