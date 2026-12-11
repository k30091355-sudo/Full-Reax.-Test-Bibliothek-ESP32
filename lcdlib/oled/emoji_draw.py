# lcdlib/oled/emoji_draw.py
# Emojis zeichnen – in jeder Größe (8 bis 128 Punkte).
#
# Die Formen der Emojis stehen kompakt in emoji_data.py (erzeugt von
# tools/emoji_quelle.py, dort lesbar). Erst beim Zeichnen werden sie in
# Formen umgewandelt und spaltenweise gerastert:
# ("e", cx, cy, rx, ry, teil)   Ellipse; teil 0 = ganz, 1 = untere, -1 = obere Hälfte
# ("p", ((x, y), ...))          konvexes Vieleck
# ("c", x0, y0, x1, y1, r)      dicke Linie mit runden Enden
# ("d", form_a, form_b)         form_a ohne form_b
# Alle Werte im Quadrat 0..1 (x nach rechts, y nach unten).

from .emoji_data import (SMILEYS, SYMBOLS, ORDER, ALL, ALIASES, SCALE,  # noqa: F401
                         ANIMATIONS, ANIM_ALIASES)


def norm(name):
    n = str(name).strip().lower().replace(" ", "_").replace("-", "_")
    for a, b in (("ae", "ä"), ("oe", "ö"), ("ue", "ü")):
        cand = n.replace(a, b)
        if cand in ALL or cand in ALIASES:
            n = cand
            break
    return ALIASES.get(n, n)


def exists(name):
    return norm(name) in ALL


def anim_norm(name):
    n = str(name).strip().lower().replace(" ", "_").replace("-", "_")
    for a, b in (("ae", "ä"), ("oe", "ö"), ("ue", "ü")):
        cand = n.replace(a, b)
        if cand in ANIMATIONS or cand in ANIM_ALIASES:
            n = cand
            break
    return ANIM_ALIASES.get(n, n)


# ================================================================ Formen lesen
def _shape(d, i):
    t = d[i]
    k = t >> 4
    if k == 1:
        return ("e", d[i + 1] / SCALE, d[i + 2] / SCALE, d[i + 3] / SCALE, d[i + 4] / SCALE,
                (t & 15) - 1), i + 5
    if k == 2:
        n = t & 15
        pts = tuple((d[i + 1 + 2 * j] / SCALE, d[i + 2 + 2 * j] / SCALE) for j in range(n))
        return ("p", pts), i + 1 + 2 * n
    if k == 3:
        return ("c", d[i + 1] / SCALE, d[i + 2] / SCALE, d[i + 3] / SCALE, d[i + 4] / SCALE,
                d[i + 5] / SCALE), i + 6
    a, i = _shape(d, i + 1)
    b, i = _shape(d, i)
    return ("d", a, b), i


def layers(name):
    """Ebenen [(farbe, form), ...] eines Emojis (erst beim Zeichnen erzeugt)."""
    d = ALL[name]
    out = []
    i = 0
    while i < len(d):
        s, j = _shape(d, i + 1)
        out.append((d[i], s))
        i = j
    return out


# ================================================================ Rastern
def _ellipse(s, u):
    _, cx, cy, rx, ry, teil = s
    dx = (u - cx) / rx
    if dx <= -1 or dx >= 1:
        return None
    d = ry * (1 - dx * dx) ** 0.5
    a, b = cy - d, cy + d
    if teil == 1:
        a = cy
    elif teil == -1:
        b = cy
    return (a, b)


def _poly(pts, u):
    lo = hi = None
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        if x0 == x1:
            if u == x0:
                for y in (y0, y1):
                    lo = y if lo is None or y < lo else lo
                    hi = y if hi is None or y > hi else hi
            continue
        if (x0 <= u <= x1) or (x1 <= u <= x0):
            y = y0 + (y1 - y0) * (u - x0) / (x1 - x0)
            lo = y if lo is None or y < lo else lo
            hi = y if hi is None or y > hi else hi
    return None if lo is None else (lo, hi)


def _capsule(s, u):
    _, x0, y0, x1, y1, r = s
    dx, dy = x1 - x0, y1 - y0
    ln = (dx * dx + dy * dy) ** 0.5
    parts = [_ellipse(("e", x0, y0, r, r, 0), u), _ellipse(("e", x1, y1, r, r, 0), u)]
    if ln > 0:
        nx, ny = -dy / ln * r, dx / ln * r
        parts.append(_poly(((x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                            (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)), u))
    lo = hi = None
    for p in parts:
        if p is not None:
            lo = p[0] if lo is None or p[0] < lo else lo
            hi = p[1] if hi is None or p[1] > hi else hi
    return None if lo is None else (lo, hi)


def spans(s, u):
    """Bereiche (von, bis) der Form in der Spalte u (0..1)."""
    k = s[0]
    if k == "e":
        r = _ellipse(s, u)
    elif k == "p":
        r = _poly(s[1], u)
    elif k == "c":
        r = _capsule(s, u)
    else:
        a = spans(s[1], u)
        b = spans(s[2], u)
        if not b:
            return a
        out = []
        for a0, a1 in a:
            for b0, b1 in b:
                if b1 <= a0 or b0 >= a1:
                    continue
                if b0 > a0:
                    out.append((a0, b0))
                a0 = max(a0, b1)
            if a1 > a0:
                out.append((a0, a1))
        return out
    return [r] if r is not None else []


# -------------------------------------------------- Spiegeln / Verschieben
# ================================================================ Zeichnen
from math import ceil as _ceil, floor as _floor  # noqa: E402

_cache = {}
_CACHE_MAX = 6               # fertig gezeichnete Emojis merken (für Animationen)


def render(name, size):
    """Emoji als Spalten (Liste von Zahlen, Bit 0 = oben), size x size Punkte.
    None, wenn es das Emoji nicht gibt."""
    key = norm(name)
    if key not in ALL:
        return None
    size = max(4, int(size))
    ck = (key, size)
    cols = _cache.get(ck)
    if cols is not None:
        return cols
    lay = layers(key)
    cols = []
    S = float(size)
    for x in range(size):
        u = (x + 0.5) / S
        bits = 0
        for c, s in lay:
            for a, b in spans(s, u):
                y0 = _ceil(a * S - 0.5 - 1e-6)
                y1 = _floor(b * S - 0.5 + 1e-6)
                if y1 < y0:
                    # dünne Linien und Bögen nicht verschwinden lassen
                    if s[0] in "cd" and b - a > 0.5 / S:
                        y0 = y1 = int((a + b) / 2 * S)
                    else:
                        continue
                y0 = max(0, y0)
                y1 = min(size - 1, y1)
                if y1 < y0:
                    continue
                m = ((1 << (y1 - y0 + 1)) - 1) << y0
                if c:
                    bits |= m
                else:
                    bits &= ~m
        cols.append(bits)
    if len(_cache) >= _CACHE_MAX:
        _cache.pop(next(iter(_cache)))
    _cache[ck] = cols
    return cols
