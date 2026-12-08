# lcdlib/oled/canvas.py
# Zeichenfläche im Speicher. Bei zwei OLEDs nebeneinander ist sie doppelt so
# breit (256 x 64): Links liegt das erste OLED, rechts das zweite. Alles, was
# über die Mitte gezeichnet wird, erscheint auf beiden.
#
# Aufbau wie im OLED: je 8 Punkte übereinander sind ein Byte (Bit 0 = oben).
# Gezeichnet wird spaltenweise; eine Spalte ist eine Zahl, Bit 0 = oberster Punkt.

COPY = 0        # Spalte übernehmen (auch dunkle Punkte)
SET = 1         # nur helle Punkte dazu
CLEAR = 2       # helle Punkte der Spalte löschen


class Canvas:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.pages = (height + 7) // 8
        self.buf = bytearray(width * self.pages)
        self.lo = [width] * self.pages      # geänderter Bereich je Seite
        self.hi = [-1] * self.pages

    # -------------------------------------------------- Änderungen merken
    def dirty_all(self):
        for p in range(self.pages):
            self.lo[p] = 0
            self.hi[p] = self.w - 1

    def clean(self):
        for p in range(self.pages):
            self.lo[p] = self.w
            self.hi[p] = -1

    def is_dirty(self):
        for p in range(self.pages):
            if self.hi[p] >= self.lo[p]:
                return True
        return False

    # -------------------------------------------------- Grundbefehl: eine Spalte
    def column(self, x, y, bits, h, mode=COPY):
        """h Punkte ab (x, y) nach unten setzen; bits: Bit 0 = Punkt bei y."""
        if x < 0 or x >= self.w or h <= 0:
            return
        if y < 0:
            if y + h <= 0:
                return
            bits >>= -y
            h += y
            y = 0
        if y + h > self.h:
            h = self.h - y
            if h <= 0:
                return
        mask = (1 << h) - 1
        bits &= mask
        s = y & 7
        bits <<= s
        mask <<= s
        p = y >> 3
        w = self.w
        buf = self.buf
        while mask:
            m = mask & 0xFF
            if m:
                i = p * w + x
                old = buf[i]
                b = bits & 0xFF
                if mode == COPY:
                    new = (old & ~m & 0xFF) | b
                elif mode == SET:
                    new = old | b
                else:
                    new = old & ~b & 0xFF
                if new != old:
                    buf[i] = new
                    if x < self.lo[p]:
                        self.lo[p] = x
                    if x > self.hi[p]:
                        self.hi[p] = x
            mask >>= 8
            bits >>= 8
            p += 1

    def get_column(self, x, y, h):
        """h Punkte ab (x, y) als Zahl lesen (Bit 0 = Punkt bei y)."""
        v = 0
        for i in range(h):
            v |= self.get(x, y + i) << i
        return v

    # -------------------------------------------------- Punkte und Formen
    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return (self.buf[(y >> 3) * self.w + x] >> (y & 7)) & 1
        return 0

    def pixel(self, x, y, c=1):
        self.column(x, y, 1 if c else 0, 1)

    def fill_rect(self, x, y, w, h, c=1):
        if w <= 0 or h <= 0:
            return
        bits = (1 << h) - 1 if c else 0
        x0 = max(0, x)
        x1 = min(self.w, x + w)
        for xx in range(x0, x1):
            self.column(xx, y, bits, h)

    def rect(self, x, y, w, h, c=1):
        if w <= 0 or h <= 0:
            return
        self.fill_rect(x, y, w, 1, c)
        self.fill_rect(x, y + h - 1, w, 1, c)
        self.fill_rect(x, y, 1, h, c)
        self.fill_rect(x + w - 1, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        n = 0
        while n <= 4096:
            self.pixel(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy
            n += 1

    def circle(self, cx, cy, r, c=1, fill=False):
        r = int(r)
        if r < 0:
            return
        if fill:
            for dx in range(-r, r + 1):
                dy = int((r * r - dx * dx) ** 0.5 + 0.5)
                h = 2 * dy + 1
                self.column(cx + dx, cy - dy, ((1 << h) - 1) if c else 0, h)
            return
        x, y, err = r, 0, 1 - r
        while x >= y:
            for px, py in ((x, y), (y, x), (-y, x), (-x, y), (-x, -y), (-y, -x), (y, -x), (x, -y)):
                self.pixel(cx + px, cy + py, c)
            y += 1
            if err < 0:
                err += 2 * y + 1
            else:
                x -= 1
                err += 2 * (y - x) + 1

    def blit(self, x, y, cols, h, mode=COPY, invert=False):
        """Spalten (Liste von Zahlen) ab (x, y) zeichnen."""
        full = (1 << h) - 1
        for i, b in enumerate(cols):
            self.column(x + i, y, (b ^ full) if invert else b, h, mode)

    # -------------------------------------------------- Ganze Fläche
    def clear(self):
        buf = self.buf
        for p in range(self.pages):
            lo, hi = self.w, -1
            base = p * self.w
            for x in range(self.w):
                if buf[base + x]:
                    buf[base + x] = 0
                    if x < lo:
                        lo = x
                    hi = x
            if hi >= 0:
                self.lo[p] = min(self.lo[p], lo)
                self.hi[p] = max(self.hi[p], hi)

    def scroll_pages(self, n):
        """Alles um n Seiten (n*8 Punkte) nach oben schieben, unten leer."""
        if n <= 0:
            return
        w = self.w
        P = self.pages
        if n >= P:
            self.clear()
            return
        self.buf[0:(P - n) * w] = self.buf[n * w:P * w]
        for i in range((P - n) * w, P * w):
            self.buf[i] = 0
        self.dirty_all()
