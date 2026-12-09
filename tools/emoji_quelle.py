#!/usr/bin/env python3
"""
emoji_quelle.py – Quelle der OLED-Emojis (lesbar) und Erzeuger von
lcdlib/oled/emoji_data.py (kompakt für den ESP32).

Die Emojis sind aus Formen gebaut (Kreise, Ellipsen, Vielecke, dicke
Linien) in einem Quadrat von 0 bis 1. Auf dem ESP32 würden diese Formen als
Python-Zahlen rund 40 KB Arbeitsspeicher belegen – darum werden sie hier in
Bytes umgewandelt (eine Zahl = ein Byte, Schritt 1/200): zusammen ca. 2 KB.

Eigenes Emoji dazu: unten bei SMILEYS oder SYMBOLS eintragen, dann

    python tools/emoji_quelle.py           -> lcdlib/oled/emoji_data.py neu schreiben
    python tools/emoji_quelle.py --check   -> nur prüfen, ob sie aktuell ist
    python tools/oled_bild.py              -> Bild aller Emojis für docs/OLED.md
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "lcdlib", "oled", "emoji_data.py")
SCALE = 200

# ================================================================ Formen
# ("e", cx, cy, rx, ry, teil)   Ellipse; teil 0 = ganz, 1 = untere, -1 = obere Hälfte
# ("p", ((x, y), ...))          konvexes Vieleck
# ("c", x0, y0, x1, y1, r)      dicke Linie mit runden Enden (Radius r)
# ("d", form_a, form_b)         form_a ohne form_b
# Farbe 1 = hell (leuchtet), 0 = dunkel. Gesichter sind hell, Augen und Mund dunkel.


def E(cx, cy, rx, ry=None, teil=0):
    return ("e", cx, cy, rx, rx if ry is None else ry, teil)


def P(*pts):
    return ("p", pts)


def C(x0, y0, x1, y1, r):
    return ("c", x0, y0, x1, y1, r)


def D(a, b):
    return ("d", a, b)


def R(x0, y0, x1, y1):
    return ("p", ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))


def mirror_y(s):
    """Form oben/unten spiegeln (z. B. Daumen hoch -> Daumen runter)."""
    k = s[0]
    if k == "e":
        return ("e", s[1], 1 - s[2], s[3], s[4], -s[5])
    if k == "p":
        return ("p", tuple((x, 1 - y) for x, y in s[1]))
    if k == "c":
        return ("c", s[1], 1 - s[2], s[3], 1 - s[4], s[5])
    return ("d", mirror_y(s[1]), mirror_y(s[2]))


def move(s, dx, dy, f=1.0):
    """Form verschieben und um f vergrößern (Mittelpunkt 0,0)."""
    k = s[0]
    if k == "e":
        return ("e", s[1] * f + dx, s[2] * f + dy, s[3] * f, s[4] * f, s[5])
    if k == "p":
        return ("p", tuple((x * f + dx, y * f + dy) for x, y in s[1]))
    if k == "c":
        return ("c", s[1] * f + dx, s[2] * f + dy, s[3] * f + dx, s[4] * f + dy, s[5] * f)
    return ("d", move(s[1], dx, dy, f), move(s[2], dx, dy, f))


# ================================================================ Bausteine
def heart(cx, cy, w):
    """Herz: Mitte (cx, cy) der beiden Bögen, halbe Breite w."""
    r = w * 0.53
    return [E(cx - w * 0.47, cy, r), E(cx + w * 0.47, cy, r),
            P((cx - w * 0.97, cy + w * 0.16), (cx + w * 0.97, cy + w * 0.16),
              (cx, cy + w * 1.12))]


def star(cx, cy, ro, ri):
    import math
    outer, inner = [], []
    for i in range(5):
        a = -math.pi / 2 + i * 2 * math.pi / 5
        outer.append((cx + ro * math.cos(a), cy + ro * math.sin(a)))
        a += math.pi / 5
        inner.append((cx + ri * math.cos(a), cy + ri * math.sin(a)))
    parts = [P(*inner)]
    for i in range(5):
        parts.append(P(inner[i - 1], outer[i], inner[i]))
    return parts


def _z(x, y, s, r):
    return [C(x, y, x + s, y, r), C(x + s, y, x, y + s, r), C(x, y + s, x + s, y + s, r)]


FACE = E(0.5, 0.5, 0.48)
EYES = [E(0.35, 0.37, 0.07, 0.11), E(0.65, 0.37, 0.07, 0.11)]
SMILE = D(E(0.5, 0.55, 0.29, 0.24, 1), E(0.5, 0.52, 0.33, 0.19))
FROWN = D(E(0.5, 0.80, 0.26, 0.17, -1), E(0.5, 0.85, 0.30, 0.15))


def happy_eye(cx, cy=0.40, w=0.10):
    """geschlossenes, fröhliches Auge  ^ """
    return D(E(cx, cy, w, w * 1.0, -1), E(cx, cy + w * 0.45, w * 1.15, w * 0.9))


def closed_eye(cx, cy=0.36, w=0.10):
    """geschlossenes, entspanntes Auge  u """
    return D(E(cx, cy, w, w * 0.9, 1), E(cx, cy - w * 0.45, w * 1.15, w * 0.9))


def _squeeze():
    """zusammengekniffene Augen  >  <"""
    return [C(0.25, 0.29, 0.42, 0.37, 0.035), C(0.42, 0.37, 0.25, 0.45, 0.035),
            C(0.75, 0.29, 0.58, 0.37, 0.035), C(0.58, 0.37, 0.75, 0.45, 0.035)]


SQUEEZE = _squeeze()


def tear(x, y, r=0.05):
    """Träne: Tropfen, Spitze oben, (x, y) = Mitte des runden Teils."""
    return [E(x, y, r, r * 1.25), P((x - r * 0.9, y - r * 0.25), (x + r * 0.9, y - r * 0.25),
                                    (x, y - r * 2.1))]


def _f(*layers):
    """Ebenen: (farbe, form) oder (farbe, [formen])."""
    out = []
    for c, s in layers:
        if isinstance(s, list):
            for x in s:
                out.append((c, x))
        else:
            out.append((c, s))
    return tuple(out)


# ================================================================ Emojis
# Reihenfolge = Reihenfolge in oled.emojis()
SMILEYS = (
    ("glücklich", _f((1, FACE), (0, EYES), (0, SMILE))),
    ("lachen", _f((1, FACE), (0, EYES), (0, E(0.5, 0.56, 0.30, 0.27, 1)),
                  (1, R(0.24, 0.555, 0.76, 0.62)))),
    ("grinsen", _f((1, FACE), (0, happy_eye(0.33)), (0, happy_eye(0.67)),
                   (0, E(0.5, 0.55, 0.32, 0.28, 1)), (1, R(0.19, 0.545, 0.81, 0.64)),
                   (0, [C(0.36, 0.55, 0.36, 0.64, 0.012), C(0.5, 0.55, 0.5, 0.64, 0.012),
                        C(0.64, 0.55, 0.64, 0.64, 0.012)]))),
    ("mittel", _f((1, FACE), (0, EYES), (0, C(0.32, 0.68, 0.68, 0.68, 0.04)))),
    ("unsicher", _f((1, FACE), (0, EYES), (0, C(0.33, 0.73, 0.67, 0.65, 0.04)))),
    ("traurig", _f((1, FACE), (0, EYES), (0, FROWN))),
    ("weinen", _f((1, FACE), (0, EYES), (0, FROWN),
                  (0, [E(0.76, 0.58, 0.065, 0.08), P((0.70, 0.565), (0.82, 0.565), (0.76, 0.44))]))),
    ("zwinkern", _f((1, FACE), (0, EYES[0]), (0, happy_eye(0.65, 0.41)), (0, SMILE))),
    ("verliebt", _f((1, FACE), (0, heart(0.33, 0.34, 0.12)), (0, heart(0.67, 0.34, 0.12)),
                    (0, SMILE))),
    ("cool", _f((1, FACE),
                (0, [E(0.32, 0.38, 0.15, 0.10, 1), R(0.17, 0.30, 0.47, 0.385),
                     E(0.68, 0.38, 0.15, 0.10, 1), R(0.53, 0.30, 0.83, 0.385),
                     R(0.08, 0.305, 0.92, 0.345)]),
                (0, D(E(0.52, 0.56, 0.26, 0.20, 1), E(0.50, 0.52, 0.31, 0.17))))),
    ("überrascht", _f((1, FACE), (0, [E(0.35, 0.36, 0.08, 0.10), E(0.65, 0.36, 0.08, 0.10)]),
                      (0, [C(0.25, 0.17, 0.43, 0.15, 0.03), C(0.57, 0.15, 0.75, 0.17, 0.03)]),
                      (0, E(0.5, 0.71, 0.10, 0.13)))),
    ("wütend", _f((1, FACE), (0, [E(0.35, 0.42, 0.07, 0.08), E(0.65, 0.42, 0.07, 0.08)]),
                  (0, [C(0.21, 0.23, 0.44, 0.33, 0.045), C(0.56, 0.33, 0.79, 0.23, 0.045)]),
                  (0, D(E(0.5, 0.82, 0.22, 0.15, -1), E(0.5, 0.87, 0.26, 0.14))))),
    ("zunge", _f((1, FACE), (0, EYES), (0, C(0.30, 0.62, 0.70, 0.62, 0.04)),
                 (0, E(0.58, 0.68, 0.11, 0.15, 1)), (0, R(0.47, 0.62, 0.69, 0.68)),
                 (1, C(0.58, 0.67, 0.58, 0.75, 0.018)))),
    ("schlafen", _f((1, move(FACE, 0.0, 0.10, 0.86)),
                    (0, [closed_eye(0.31, 0.50, 0.09), closed_eye(0.56, 0.50, 0.09)]),
                    (0, E(0.43, 0.76, 0.06, 0.06)),
                    (1, _z(0.74, 0.05, 0.14, 0.025) + _z(0.88, 0.25, 0.09, 0.02)))),
    ("kuss", _f((1, move(FACE, 0.0, 0.05, 0.9)), (0, E(0.32, 0.40, 0.06, 0.10)),
                (0, happy_eye(0.60, 0.43, 0.09)),
                (0, [C(0.40, 0.64, 0.47, 0.69, 0.03), C(0.47, 0.69, 0.40, 0.74, 0.03),
                     C(0.40, 0.74, 0.47, 0.79, 0.03), C(0.47, 0.79, 0.40, 0.84, 0.03)]),
                (0, heart(0.80, 0.80, 0.15)), (1, heart(0.80, 0.80, 0.11)))),
    ("tot", _f((1, FACE),
               (0, [C(0.27, 0.29, 0.43, 0.45, 0.035), C(0.43, 0.29, 0.27, 0.45, 0.035),
                    C(0.57, 0.29, 0.73, 0.45, 0.035), C(0.73, 0.29, 0.57, 0.45, 0.035)]),
               (0, E(0.5, 0.71, 0.09, 0.09)))),
    ("genervt", _f((1, FACE), (0, [E(0.35, 0.38, 0.11, 0.08, 1), E(0.65, 0.38, 0.11, 0.08, 1),
                                   C(0.23, 0.38, 0.47, 0.38, 0.03), C(0.53, 0.38, 0.77, 0.38, 0.03)]),
                   (0, C(0.38, 0.72, 0.64, 0.70, 0.04)))),
    ("kneifen", _f((1, FACE), (0, SQUEEZE), (0, E(0.5, 0.58, 0.28, 0.25, 1)))),
    ("lachtränen", _f((1, move(FACE, 0.07, 0.07, 0.86)),
                      (0, happy_eye(0.35, 0.40, 0.09)), (0, happy_eye(0.65, 0.40, 0.09)),
                      (0, E(0.5, 0.56, 0.27, 0.25, 1)), (1, R(0.25, 0.555, 0.75, 0.62)),
                      (0, [E(0.10, 0.58, 0.10, 0.12), E(0.90, 0.58, 0.10, 0.12)]),
                      (1, [E(0.09, 0.62, 0.065, 0.08), P((0.03, 0.605), (0.15, 0.605), (0.10, 0.47)),
                           E(0.91, 0.62, 0.065, 0.08), P((0.85, 0.605), (0.97, 0.605), (0.90, 0.47))]))),
)


def _thumb():
    return [R(0.30, 0.44, 0.78, 0.90), E(0.78, 0.55, 0.08, 0.11), E(0.78, 0.67, 0.08, 0.06),
            E(0.78, 0.78, 0.08, 0.06), E(0.75, 0.86, 0.08, 0.05),
            C(0.40, 0.50, 0.50, 0.12, 0.09), R(0.08, 0.46, 0.24, 0.92)]


def _thumb_lines():
    return [C(0.56, 0.61, 0.78, 0.61, 0.015), C(0.56, 0.72, 0.78, 0.72, 0.015),
            C(0.56, 0.83, 0.76, 0.83, 0.015)]


def _arrow(direction):
    pts = [C(0.20, 0.5, 0.62, 0.5, 0.08), P((0.52, 0.18), (0.90, 0.5), (0.52, 0.82))]
    if direction == "links":
        return [_flip_x(s) for s in pts]
    if direction in ("hoch", "runter"):
        pts = [_swap(s) for s in pts]
        return [mirror_y(s) for s in pts] if direction == "hoch" else pts
    return pts


def _flip_x(s):
    if s[0] == "p":
        return ("p", tuple((1 - x, y) for x, y in s[1]))
    if s[0] == "c":
        return ("c", 1 - s[1], s[2], 1 - s[3], s[4], s[5])
    return ("e", 1 - s[1], s[2], s[3], s[4], s[5])


def _swap(s):
    if s[0] == "p":
        return ("p", tuple((y, x) for x, y in s[1]))
    if s[0] == "c":
        return ("c", s[2], s[1], s[4], s[3], s[5])
    return ("e", s[2], s[1], s[4], s[3], s[5])


def _sun():
    import math
    rays = []
    for i in range(8):
        a = i * math.pi / 4
        c, s = math.cos(a), math.sin(a)
        rays.append(C(0.5 + 0.32 * c, 0.5 + 0.32 * s, 0.5 + 0.44 * c, 0.5 + 0.44 * s, 0.045))
    return [E(0.5, 0.5, 0.22)] + rays


SYMBOLS = (
    ("herz", _f((1, heart(0.5, 0.34, 0.46)))),
    ("herz_leer", _f((1, heart(0.5, 0.34, 0.46)), (0, heart(0.5, 0.355, 0.34)))),
    ("herz_gebrochen", _f((1, heart(0.5, 0.34, 0.46)),
                          (0, [C(0.50, 0.16, 0.43, 0.40, 0.035), C(0.43, 0.40, 0.58, 0.58, 0.035),
                               C(0.58, 0.58, 0.48, 0.90, 0.035)]))),
    ("stern", _f((1, star(0.5, 0.54, 0.48, 0.20)))),
    ("sonne", _f((1, _sun()))),
    ("mond", _f((1, D(E(0.48, 0.5, 0.42), E(0.68, 0.40, 0.36))))),
    ("wolke", _f((1, [E(0.30, 0.60, 0.17), E(0.52, 0.46, 0.23), E(0.74, 0.60, 0.16),
                      R(0.30, 0.55, 0.74, 0.77)]))),
    ("blitz", _f((1, [P((0.62, 0.02), (0.22, 0.56), (0.50, 0.56), (0.56, 0.40)),
                      P((0.56, 0.40), (0.80, 0.40), (0.36, 0.98), (0.47, 0.56))]))),
    ("regen", _f((1, [E(0.30, 0.42, 0.16), E(0.52, 0.30, 0.22), E(0.74, 0.43, 0.15),
                      R(0.30, 0.40, 0.74, 0.58)]),
                 (1, [C(0.30, 0.70, 0.24, 0.86, 0.035), C(0.52, 0.70, 0.46, 0.86, 0.035),
                      C(0.74, 0.70, 0.68, 0.86, 0.035)]))),
    ("haken", _f((1, [C(0.16, 0.54, 0.40, 0.78, 0.08), C(0.40, 0.78, 0.86, 0.22, 0.08)]))),
    ("kreuz", _f((1, [C(0.20, 0.20, 0.80, 0.80, 0.08), C(0.80, 0.20, 0.20, 0.80, 0.08)]))),
    ("achtung", _f((1, P((0.5, 0.04), (0.98, 0.92), (0.02, 0.92))),
                   (0, [C(0.5, 0.36, 0.5, 0.62, 0.055), E(0.5, 0.78, 0.06)]))),
    ("note", _f((1, [E(0.34, 0.78, 0.17, 0.13), R(0.45, 0.14, 0.52, 0.78),
                     C(0.50, 0.16, 0.74, 0.40, 0.05)]))),
    ("pokal", _f((1, [E(0.5, 0.12, 0.30, 0.42, 1), R(0.20, 0.06, 0.80, 0.13),
                      D(E(0.20, 0.30, 0.13, 0.15), E(0.20, 0.30, 0.06, 0.08)),
                      D(E(0.80, 0.30, 0.13, 0.15), E(0.80, 0.30, 0.06, 0.08)),
                      R(0.45, 0.50, 0.55, 0.74), R(0.36, 0.72, 0.64, 0.80),
                      R(0.26, 0.80, 0.74, 0.92)]),
                 (0, star(0.5, 0.29, 0.13, 0.055)))),
    ("krone", _f((1, [R(0.12, 0.56, 0.88, 0.82), P((0.12, 0.58), (0.12, 0.26), (0.36, 0.58)),
                      P((0.30, 0.58), (0.5, 0.20), (0.70, 0.58)),
                      P((0.64, 0.58), (0.88, 0.26), (0.88, 0.58)),
                      E(0.12, 0.24, 0.06), E(0.5, 0.17, 0.06), E(0.88, 0.24, 0.06)]),
                 (0, [E(0.32, 0.69, 0.05), E(0.5, 0.69, 0.05), E(0.68, 0.69, 0.05)]))),
    ("stoppuhr", _f((1, D(E(0.5, 0.57, 0.41), E(0.5, 0.57, 0.32))),
                    (1, [R(0.42, 0.03, 0.58, 0.10), R(0.46, 0.08, 0.54, 0.17),
                         C(0.80, 0.20, 0.86, 0.26, 0.04),
                         C(0.5, 0.57, 0.66, 0.38, 0.04), E(0.5, 0.57, 0.06)]))),
    ("daumen_hoch", _f((1, _thumb()), (0, _thumb_lines()))),
    ("daumen_runter", _f((1, [mirror_y(s) for s in _thumb()]),
                         (0, [mirror_y(s) for s in _thumb_lines()]))),
    ("pfeil_rechts", _f((1, _arrow("rechts")))),
    ("pfeil_links", _f((1, _arrow("links")))),
    ("pfeil_hoch", _f((1, _arrow("hoch")))),
    ("pfeil_runter", _f((1, _arrow("runter")))),
)


ALIASES = {
    "gut": "glücklich", "froh": "glücklich", "smiley": "glücklich", "happy": "glücklich",
    "schlecht": "traurig", "neutral": "mittel", "naja": "mittel", "super": "lachen",
    "sehr_gut": "grinsen", "heulen": "weinen", "sauer": "wütend", "böse": "wütend",
    "sonnenbrille": "cool", "erstaunt": "überrascht", "staunen": "überrascht",
    "ko": "tot", "schlaf": "schlafen", "müde": "schlafen", "verwirrt": "unsicher",
    "zwinkernd": "zwinkern", "liebe": "verliebt", "küsschen": "kuss", "lol": "lachtränen",
    "herz_voll": "herz", "ok": "haken", "richtig": "haken", "falsch": "kreuz", "x": "kreuz",
    "warnung": "achtung", "musik": "note", "uhr": "stoppuhr", "sieger": "pokal",
    "gewinner": "pokal", "daumen": "daumen_hoch", "like": "daumen_hoch",
    "rechts": "pfeil_rechts", "links": "pfeil_links", "hoch": "pfeil_hoch", "runter": "pfeil_runter",
}



# ================================================================ Animationen
# Bilder, die nur in Animationen vorkommen (nicht in oled.emojis()).
_SLEEP_FACE = (1, move(FACE, 0.0, 0.10, 0.86))
_SLEEP_EYES = (0, [closed_eye(0.31, 0.50, 0.09), closed_eye(0.56, 0.50, 0.09)])
_SLEEP_MOUTH = (0, E(0.43, 0.76, 0.06, 0.06))

FRAMES = (
    ("_blinzeln", _f((1, FACE), (0, [C(0.28, 0.38, 0.42, 0.38, 0.03),
                                     C(0.58, 0.38, 0.72, 0.38, 0.03)]), (0, SMILE))),
    ("_halb_zu", _f((1, FACE), (0, [E(0.35, 0.39, 0.075, 0.05), E(0.65, 0.39, 0.075, 0.05)]),
                    (0, SMILE))),
    ("_träne1", _f((1, FACE), (0, EYES), (0, FROWN),
                   (0, tear(0.35, 0.53) + tear(0.65, 0.53)))),
    ("_träne2", _f((1, FACE), (0, EYES), (0, FROWN),
                   (0, tear(0.22, 0.60, 0.045) + tear(0.78, 0.60, 0.045)))),
    ("_träne3", _f((1, FACE), (0, EYES), (0, FROWN),
                   (0, tear(0.15, 0.72, 0.04) + tear(0.85, 0.72, 0.04)))),
    ("_lachen_zu", _f((1, FACE), (0, happy_eye(0.35, 0.38)), (0, happy_eye(0.65, 0.38)),
                      (0, E(0.5, 0.56, 0.30, 0.27, 1)), (1, R(0.24, 0.555, 0.76, 0.62)))),
    ("_schlafen_0", _f(_SLEEP_FACE, _SLEEP_EYES, _SLEEP_MOUTH)),
    ("_schlafen_1", _f(_SLEEP_FACE, _SLEEP_EYES, (0, E(0.43, 0.76, 0.045, 0.045)),
                       (1, _z(0.74, 0.05, 0.14, 0.025)))),
    ("_verliebt_gross", _f((1, FACE), (0, heart(0.33, 0.33, 0.15)), (0, heart(0.67, 0.33, 0.15)),
                           (0, SMILE))),
    ("_mund_auf", _f((1, FACE), (0, EYES), (0, E(0.5, 0.68, 0.14, 0.12)))),
)

# Name -> Schritte (Bild, Millisekunden, dx %, dy %, Größe %)
#   dx/dy: Verschiebung in Prozent der Emoji-Größe, Größe: 100 = normal
ANIMATIONS = {
    "blinzeln": (("glücklich", 900, 0, 0, 100), ("_halb_zu", 60, 0, 0, 100),
                 ("_blinzeln", 120, 0, 0, 100), ("_halb_zu", 60, 0, 0, 100),
                 ("glücklich", 600, 0, 0, 100)),
    "zwinkern": (("glücklich", 600, 0, 0, 100), ("zwinkern", 500, 0, 0, 100),
                 ("glücklich", 400, 0, 0, 100)),
    "kneifen": (("glücklich", 500, 0, 0, 100), ("_halb_zu", 80, 0, 0, 100),
                ("kneifen", 700, 0, 0, 100), ("_halb_zu", 80, 0, 0, 100),
                ("glücklich", 400, 0, 0, 100)),
    "weinen": (("traurig", 500, 0, 0, 100), ("_träne1", 250, 0, 0, 100),
               ("_träne2", 250, 0, 0, 100), ("_träne3", 250, 0, 0, 100),
               ("traurig", 150, 0, 0, 100)),
    "lachen": (("lachen", 200, 0, 0, 100), ("_lachen_zu", 200, 0, -6, 100),
               ("lachen", 200, 0, 0, 100), ("_lachen_zu", 200, 0, -6, 100),
               ("lachen", 300, 0, 0, 100)),
    "schlafen": (("_schlafen_0", 500, 0, 0, 100), ("_schlafen_1", 500, 0, 0, 100),
                 ("schlafen", 700, 0, 0, 100)),
    "verliebt": (("verliebt", 300, 0, 0, 100), ("_verliebt_gross", 300, 0, 0, 100),
                 ("verliebt", 300, 0, 0, 100), ("_verliebt_gross", 300, 0, 0, 100)),
    "herz": (("herz", 250, 0, 0, 80), ("herz", 150, 0, 0, 100), ("herz", 150, 0, 0, 85),
             ("herz", 400, 0, 0, 100)),
    "wütend": (("wütend", 120, -5, 0, 100), ("wütend", 120, 5, 0, 100),
               ("wütend", 120, -5, 0, 100), ("wütend", 120, 5, 0, 100),
               ("wütend", 300, 0, 0, 100)),
    "überrascht": (("glücklich", 500, 0, 0, 100), ("überrascht", 150, 0, -8, 100),
                   ("überrascht", 600, 0, 0, 100)),
    "staunen": (("mittel", 400, 0, 0, 100), ("_mund_auf", 700, 0, 0, 100),
                ("mittel", 300, 0, 0, 100)),
    "nicken": (("glücklich", 180, 0, 6, 100), ("glücklich", 180, 0, -2, 100),
               ("glücklich", 180, 0, 6, 100), ("glücklich", 300, 0, 0, 100)),
    "kopfschütteln": (("traurig", 150, -6, 0, 100), ("traurig", 150, 6, 0, 100),
                      ("traurig", 150, -6, 0, 100), ("traurig", 150, 6, 0, 100),
                      ("traurig", 300, 0, 0, 100)),
}

ANIM_ALIASES = {
    "blinken": "blinzeln", "augen_zu": "blinzeln", "zwinkernd": "zwinkern",
    "augen_kneifen": "kneifen", "kneifen_augen": "kneifen", "heulen": "weinen",
    "tränen": "weinen", "lachen_hüpfen": "lachen", "lol": "lachen", "müde": "schlafen",
    "liebe": "verliebt", "herzschlag": "herz", "herz_schlagen": "herz", "sauer": "wütend",
    "böse": "wütend", "erschrecken": "überrascht", "ja": "nicken", "nein": "kopfschütteln",
    "wow": "staunen",
}


# ================================================================ Umwandeln
def _num(v):
    n = int(v * SCALE + 0.5 + 1e-9)
    if not 0 <= n <= 255:
        raise ValueError("Wert {} außerhalb von 0 bis {:.2f}".format(v, 255 / SCALE))
    return n


def encode_shape(s):
    k = s[0]
    if k == "e":
        return bytes((0x10 | (s[5] + 1),)) + bytes(_num(v) for v in s[1:5])
    if k == "p":
        if len(s[1]) > 15:
            raise ValueError("Vieleck mit mehr als 15 Ecken")
        return bytes((0x20 | len(s[1]),)) + bytes(_num(v) for p in s[1] for v in p)
    if k == "c":
        return bytes((0x30,)) + bytes(_num(v) for v in s[1:6])
    return bytes((0x40,)) + encode_shape(s[1]) + encode_shape(s[2])


def encode(layers):
    out = b""
    for c, s in layers:
        out += bytes((1 if c else 0,)) + encode_shape(s)
    return out


def build():
    L = ["# lcdlib/oled/emoji_data.py",
         "# ERZEUGT von tools/emoji_quelle.py – nicht von Hand ändern.",
         "# Formen der OLED-Emojis, kompakt als Bytes (spart auf dem ESP32 rund 40 KB RAM).",
         "# Lesbar stehen sie in tools/emoji_quelle.py, gezeichnet wird in emoji_draw.py.",
         "",
         "SMILEYS = (" + ", ".join(repr(n) for n, _ in SMILEYS) + ",)",
         "SYMBOLS = (" + ", ".join(repr(n) for n, _ in SYMBOLS) + ",)",
         "ORDER = SMILEYS + SYMBOLS",
         "",
         "SCALE = {}".format(SCALE),
         "",
         "ALL = {"]
    for n, layers in SMILEYS + SYMBOLS + FRAMES:
        L.append("    {!r}: {!r},".format(n, encode(layers)))
    L += ["}", "", "ALIASES = {"]
    for a, b in ALIASES.items():
        L.append("    {!r}: {!r},".format(a, b))
    L += ["}", "", "# Animationen: Name -> ((Bild, ms, dx %, dy %, Größe %), ...)",
          "ANIMATIONS = {"]
    for a, steps in ANIMATIONS.items():
        L.append("    {!r}: {!r},".format(a, steps))
    L += ["}", "", "ANIM_ALIASES = {"]
    for a, b in ANIM_ALIASES.items():
        L.append("    {!r}: {!r},".format(a, b))
    L += ["}"]
    return "\n".join(L).rstrip() + "\n"


def main():
    text = build()
    if "--check" in sys.argv:
        old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if old != text:
            print("lcdlib/oled/emoji_data.py ist veraltet: python tools/emoji_quelle.py")
            sys.exit(1)
        print("lcdlib/oled/emoji_data.py ist aktuell.")
        return
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print("geschrieben:", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
