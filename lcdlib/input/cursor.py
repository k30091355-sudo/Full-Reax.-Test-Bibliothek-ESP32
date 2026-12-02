# lcdlib/input/cursor.py
# Cursor- und Markierungssystem für Raster (Tastaturen) und Listen (Menüs).
#
# Ein Raster besteht aus Zeilen mit "Tasten" (Key). Eine Taste kann mehrere
# Zellen breit sein (z. B. die Pfeile "<--" und "-->" oder die Rücktaste).
# Leere Stellen sind NICHT auswählbar.

CHAR = "char"
SPACE = "space"
DELETE = "delete"
PREV = "prev"
NEXT = "next"
SIGN = "sign"
DOT = "dot"

# Aussehen der Sondertasten (Zeichen oder Glyphennamen je Zelle)
LABELS = {
    SPACE: ["space"],
    DELETE: ["bs_l", "bs_r"],
    PREV: ["<", "-", "-"],
    NEXT: ["-", "-", ">"],
    SIGN: ["-"],
    DOT: ["."],
}

TOKENS = {"{SP}": SPACE, "{DEL}": DELETE, "{<}": PREV, "{>}": NEXT,
          "{-}": SIGN, "{.}": DOT}


class Key:
    def __init__(self, x, kind, value=None):
        self.x = x
        self.kind = kind
        self.value = value
        self.cells = [value] if kind == CHAR else LABELS[kind]
        self.w = len(self.cells)

    def center(self):
        return self.x + (self.w - 1) / 2

    def __repr__(self):
        return "Key({},{},{})".format(self.x, self.kind, self.value)


def parse_layout(rows, remove=()):
    """Layout aus Textzeilen erzeugen.
    Normale Zeichen = Zeichentasten, ' ' = leer (nicht auswählbar),
    {SP} Leerzeichen, {DEL} Löschen, {<} zurück, {>} weiter,
    {-} Vorzeichen, {.} Dezimalpunkt.
    'remove' enthält Tastenarten, die ausgeblendet werden."""
    grid = []
    for line in rows:
        keys = []
        x = 0
        i = 0
        while i < len(line):
            ch = line[i]
            if ch == "{":
                j = line.find("}", i)
                if j < 0:
                    raise ValueError("fehlende Klammer } in '{}'".format(line))
                tok = line[i:j + 1]
                kind = TOKENS.get(tok)
                if kind is None:
                    raise ValueError("unbekanntes Zeichen {} (erlaubt: {})".format(
                        tok, " ".join(sorted(TOKENS))))
                k = Key(x, kind)
                if kind not in remove:
                    keys.append(k)
                x += k.w
                i = j + 1
                continue
            if ch != " ":
                keys.append(Key(x, CHAR, ch))
            x += 1
            i += 1
        grid.append(keys)
    return grid


class GridCursor:
    """Bewegt eine Auswahl über ein Raster aus Key-Zeilen."""

    def __init__(self, grid, wrap=True):
        self.grid = grid
        self.wrap = wrap            # am Rand weiterspringen
        self.row = 0
        self.col = 0
        self.pref_x = None          # gemerkte Spalte für ↑/↓
        self._first()

    def _rows_with_keys(self):
        return [i for i in range(len(self.grid)) if self.grid[i]]

    def _first(self):
        rows = self._rows_with_keys()
        self.row = rows[0] if rows else 0
        self.col = 0

    def current(self):
        if not self.grid or not self.grid[self.row]:
            return None
        return self.grid[self.row][self.col]

    def reset(self):
        self._first()

    def select(self, value=None, kind=CHAR):
        """Taste mit Wert/Art auswählen. True wenn gefunden."""
        for r in range(len(self.grid)):
            for c in range(len(self.grid[r])):
                k = self.grid[r][c]
                if k.kind == kind and (value is None or k.value == value):
                    self.row, self.col = r, c
                    self.pref_x = None
                    return True
        return False

    def left(self):
        self.pref_x = None
        if self.current() is None:
            return False
        if self.col > 0:
            self.col -= 1
            return True
        if not self.wrap:
            return False
        rows = self._rows_with_keys()
        i = rows.index(self.row)
        self.row = rows[i - 1]                # vorherige Zeile (zyklisch)
        self.col = len(self.grid[self.row]) - 1
        return True

    def right(self):
        self.pref_x = None
        if self.current() is None:
            return False
        if self.col < len(self.grid[self.row]) - 1:
            self.col += 1
            return True
        if not self.wrap:
            return False
        rows = self._rows_with_keys()
        i = rows.index(self.row)
        self.row = rows[(i + 1) % len(rows)]
        self.col = 0
        return True

    def _vertical(self, step):
        rows = self._rows_with_keys()
        if not rows:
            return False
        i = rows.index(self.row)
        j = i + step
        if j < 0 or j >= len(rows):
            if not self.wrap:
                return False
            j %= len(rows)
        cur = self.current()
        cx = cur.center()
        if self.pref_x is not None and cur.x <= self.pref_x <= cur.x + cur.w - 1:
            cx = self.pref_x
        target = self.grid[rows[j]]
        best = 0
        bestd = 999
        for c in range(len(target)):
            k = target[c]
            if k.x <= cx <= k.x + k.w - 1:
                best = c
                break
            d = abs(k.center() - cx)
            if d < bestd:
                bestd = d
                best = c
        self.row = rows[j]
        self.col = best
        self.pref_x = cx
        return True

    def up(self):
        return self._vertical(-1)

    def down(self):
        return self._vertical(1)

    def move(self, direction):
        return {"up": self.up, "down": self.down,
                "left": self.left, "right": self.right}[direction]()
