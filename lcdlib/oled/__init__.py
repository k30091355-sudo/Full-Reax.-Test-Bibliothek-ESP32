# lcdlib.oled – Text und Emojis auf einem oder ZWEI OLEDs (SSD1306 / SH1106).
#
#   from lcdlib import oled
#
#   Die einfachsten Befehle (die OLEDs werden automatisch gesucht):
#   oled.print("Hallo!")                    # Text, Zeile für Zeile
#   oled.print_line(0, "Punkte: 7")         # Zeile 0 neu schreiben
#   oled.emoji("glücklich")                 # Emoji groß in der Mitte
#   oled.emoji("herz", size=32)             # kleiner
#   oled.scroll_text("Super gemacht {herz}")  # Lauftext (auch über 2 OLEDs)
#   oled.clear()                            # alles löschen
#   oled.emojis()                           # alle Emoji-Namen anzeigen
#
#   Bewegung und Animationen:
#   oled.animation("weinen")                # Smiley weint (Tränen laufen)
#   oled.animation("kneifen")               # Smiley kneift die Augen zusammen
#   oled.animationen()                      # alle Animationen anzeigen
#   oled.emoji_lauf("herz")                 # Emoji läuft über beide OLEDs
#   oled.huepfen("glücklich")               # Emoji hüpft
#   oled.wackeln("wütend")                  # Emoji wackelt
#   oled.hin_und_her("Hallo")               # Text wandert hin und her
#   oled.scroll_text("Ende", richtung="hoch")   # Lauftext nach oben
#   oled.blinken()                          # ganzes Bild blinkt
#
# Zwei OLEDs nebeneinander sind EINE breite Fläche (256 x 64 Punkte):
# x = 0..127 ist das linke OLED, x = 128..255 das rechte. Was über die Mitte
# gezeichnet wird (z. B. oled.emoji("herz")), steht halb links, halb rechts.
#
# Weitere Befehle (optional):
#   oled.init(...)  oled.print_at(x, y, "Text")  oled.show()  oled.auto_show(False)
#   oled.contrast(0..255)  oled.invert()  oled.flip()  oled.off()  oled.on()
#   oled.pixel  oled.line  oled.rect  oled.circle  oled.text_width
#   oled.width()  oled.height()  oled.count()  oled.info()  oled.emoji_demo()
#
# Verkabelung und zwei OLEDs anschließen: docs/OLED.md

from .. import state
from ..core.errors import report as _lcd_report
from ..utils import timing
from . import emoji_draw as _em
from . import font as _font
from .canvas import Canvas as _Canvas, COPY as _COPY

_out = print            # das normale print (unten wird print für das OLED definiert)

OLED_ADDRESSES = (0x3C, 0x3D)
WIDTH = 128

_s = {"scr": None, "failed": False}


def _report(message):
    """OLED-Fehler melden (Überschrift OLED-FEHLER)."""
    return _lcd_report(message, "OLED-FEHLER")


class _Screen:
    def __init__(self, displays, gap, height):
        self.displays = displays                    # [(treiber, x_start)]
        self.gap = gap
        w = len(displays) * WIDTH + gap * (len(displays) - 1)
        self.canvas = _Canvas(w, height)
        self.auto = True
        self.row = 0                                # nächste Zeile für print()

    def show(self):
        cv = self.canvas
        W = cv.w
        ok = True
        mv = memoryview(cv.buf)
        for p in range(cv.pages):
            lo, hi = cv.lo[p], cv.hi[p]
            if hi < lo:
                continue
            for d, ox in self.displays:
                a = max(lo, ox)
                b = min(hi, ox + d.width - 1)
                if a <= b:
                    ok = d.write(p, a - ox, mv[p * W + a:p * W + b + 1]) and ok
        cv.clean()
        return ok


# ================================================================ Start
def _bus(sda, scl, freq, taken):
    """Bus holen: derselbe wie beim LCD, wenn die Pins passen, sonst neu.
    taken: schon vergebene Hardware-Nummern (der ESP32 hat 0 und 1, danach
    wird Software-I²C benutzt). Das LCD hat immer Nummer 0."""
    from ..core.i2c import create_i2c
    lcd = state.lcd
    if lcd is not None and sda is None and scl is None:
        return lcd.i2c
    sda = 21 if sda is None else sda
    scl = 22 if scl is None else scl
    for l in state.lcds:
        if (l.config.sda, l.config.scl) == (sda, scl):
            return l.i2c
    hw = 0 if not state.lcds and (sda, scl) == (21, 22) and 0 not in taken else 1
    while hw in taken:
        hw += 1
    taken.append(hw)
    return create_i2c(sda, scl, freq, hw)


def _lcd_addresses(i2c):
    return [l.address for l in state.lcds if getattr(l, "i2c", None) is i2c]


def _found_text(found):
    from ..core.i2c import hexaddr
    return ", ".join(hexaddr(a) for a in found) or "nichts"


def init(sda=None, scl=None, address=None, sda2=None, scl2=None, address2=None,
         count=None, chip="SSD1306", height=64, gap=0, swap=False, flip=False,
         freq=400000, i2c=None, i2c2=None):
    """OLED(s) starten. Ohne Angaben wird automatisch gesucht.

    sda, scl      Pins des ersten OLEDs; weglassen = wie das LCD (sonst 21/22)
    address       0x3C oder 0x3D; weglassen = automatisch
    sda2, scl2    Pins des ZWEITEN OLEDs, wenn es an eigenen Pins hängt
                  (nötig, wenn beide OLEDs dieselbe Adresse haben)
    address2      Adresse des zweiten OLEDs (sonst automatisch)
    count         1 = nur ein OLED benutzen, 2 = zwei (Fehler, wenn eins fehlt);
                  weglassen = so viele, wie gefunden werden
    chip          "SSD1306" (meist 0,96") oder "SH1106" (meist 1,3")
    height        64 oder 32 (kleine 128x32-OLEDs)
    gap           Lücke zwischen den OLEDs in Punkten (Rand des Glases),
                  damit Bilder über der Mitte nicht verzerrt wirken
    swap          True: linkes und rechtes OLED tauschen
    flip          True: Bild um 180° drehen (OLED steht auf dem Kopf)"""
    from ..core.i2c import scan, hexaddr
    from .driver import OLED, CHIPS
    deinit()
    _s["failed"] = True              # bis alles geklappt hat
    if str(chip).upper() not in CHIPS:
        return _report("OLED-Typ '{}' unbekannt. Möglich: SSD1306, SH1106.".format(chip))
    if height not in (32, 64):
        return _report("height muss 64 oder 32 sein (nicht {}).".format(height))
    if count not in (None, 1, 2):
        return _report("count muss 1 oder 2 sein (nicht {}).".format(count))
    taken = []
    try:
        bus1 = i2c if i2c is not None else _bus(sda, scl, freq, taken)
    except Exception as e:
        return _report(str(getattr(e, "message", e)))
    found = scan(bus1)
    used = _lcd_addresses(bus1)
    cands = [a for a in OLED_ADDRESSES if a in found and a not in used]
    # ---------------------------------------------- erstes OLED
    if address is not None:
        if address not in found:
            return _report("Kein OLED an Adresse {}.\nGefunden: {}".format(
                hexaddr(address), _found_text(found)))
        first = address
    elif cands:
        first = cands[0]
    else:
        return _report("Kein OLED gefunden (erwartet 0x3C oder 0x3D).\nGefunden: {}\n"
                      "VCC an 3.3V, GND, SDA, SCL prüfen (Standard: SDA=21, SCL=22)."
                      .format(_found_text(found)))
    plan = [(bus1, first)]
    # ---------------------------------------------- zweites OLED
    if count != 1:
        if sda2 is not None or scl2 is not None or i2c2 is not None:
            if i2c2 is None and (sda2 is None or scl2 is None):
                return _report("Für das zweite OLED sda2 UND scl2 angeben.")
            try:
                bus2 = i2c2 if i2c2 is not None else _bus(sda2, scl2, freq, taken)
            except Exception as e:
                return _report(str(getattr(e, "message", e)))
            found2 = scan(bus2)
            a2 = address2
            if a2 is None:
                c2 = [a for a in OLED_ADDRESSES if a in found2
                      and not (bus2 is bus1 and a == first)]
                a2 = c2[0] if c2 else None
            if a2 is None or a2 not in found2:
                return _report("Zweites OLED nicht gefunden (Pins SDA={}, SCL={}).\n"
                              "Gefunden: {}".format(sda2, scl2, _found_text(found2)))
            plan.append((bus2, a2))
        elif address2 is not None:
            if address2 not in found or address2 == first:
                return _report("Zweites OLED an Adresse {} nicht gefunden.\nGefunden: {}"
                              .format(hexaddr(address2), _found_text(found)))
            plan.append((bus1, address2))
        else:
            rest = [a for a in cands if a != first]
            if rest:
                plan.append((bus1, rest[0]))
        if count == 2 and len(plan) < 2:
            return _report("Nur ein OLED gefunden ({}), count=2 verlangt zwei.\n"
                          "Zwei OLEDs am selben Bus brauchen verschiedene Adressen\n"
                          "(0x3C und 0x3D: Widerstand auf der Rückseite umlöten)\n"
                          "oder das zweite an eigene Pins: oled.init(sda2=.., scl2=..)."
                          .format(hexaddr(first)))
    if swap and len(plan) == 2:
        plan.reverse()
    # ---------------------------------------------- Treiber starten
    displays = []
    for i, (bus, a) in enumerate(plan):
        name = "OLED" if len(plan) == 1 else ("OLED links" if i == 0 else "OLED rechts")
        d = OLED(bus, a, chip, WIDTH, height, flip, name)
        if d.failed:
            return False                    # Treiber hat schon gemeldet
        displays.append((d, i * (WIDTH + gap)))
    scr = _Screen(displays, max(0, int(gap)), height)
    scr.canvas.dirty_all()                  # Bildspeicher der OLEDs leeren
    scr.show()
    _s["scr"] = scr
    _s["failed"] = False
    return True


def deinit():
    """OLEDs vergessen (beim nächsten Befehl wird neu gesucht)."""
    _s["scr"] = None
    _s["failed"] = False


def is_ready():
    """True, wenn die OLEDs gestartet sind."""
    return _s["scr"] is not None


def _scr():
    """Anzeige holen; beim ersten Mal werden die OLEDs automatisch gesucht.
    Wurde nichts gefunden, wird nur EINMAL gemeldet (bis zum nächsten init)."""
    if _s["scr"] is None and not _s["failed"]:
        init()
    return _s["scr"]


def _done(scr):
    if scr.auto:
        return scr.show()
    return True


# ================================================================ Bereiche
def _region(scr, display):
    """(x_start, breite) der ganzen Fläche oder eines OLEDs (1 = links, 2 = rechts)."""
    if display is None:
        return 0, scr.canvas.w
    n = len(scr.displays)
    if display not in (1, 2) or display > n:
        _report("display={} gibt es nicht. {}".format(
            display, "Möglich: 1 (links) oder 2 (rechts)." if n == 2 else
            "Es ist nur EIN OLED angeschlossen: display weglassen."))
        return None
    return (display - 1) * (WIDTH + scr.gap), WIDTH


# ================================================================ Text -> Spalten
_scaled = {}


def _scale(b, size):
    if size == 1:
        return b
    k = (b, size)
    v = _scaled.get(k)
    if v is None:
        v = 0
        one = (1 << size) - 1
        for i in range(8):
            if (b >> i) & 1:
                v |= one << (i * size)
        if len(_scaled) > 160:
            _scaled.clear()
        _scaled[k] = v
    return v


def _check_size(size):
    try:
        size = int(size)
    except (TypeError, ValueError):
        size = 0
    if size < 1 or size > 8:
        _report("size muss 1 bis 8 sein (1 = klein, 2 = doppelt so groß ...).")
        return None
    return size


def _cols(text, size):
    """Text als Spalten. {name} wird zum Emoji in Texthöhe ({herz}, {glücklich} ...)."""
    text = str(text)
    out = []
    h = 8 * size
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "{":
            j = text.find("}", i + 1)
            if j > i + 1 and _em.exists(text[i + 1:j]):
                out.extend(_em.render(text[i + 1:j], h))
                out.extend([0] * size)
                i = j + 1
                continue
        for b in _font.glyph(ch):
            v = _scale(b, size)
            for _ in range(size):
                out.append(v)
        out.extend([0] * size)
        i += 1
    if out:
        del out[len(out) - size:]       # kein Abstand nach dem letzten Zeichen
    return out


def text_width(text, size=1):
    """Breite eines Textes in Punkten (Emojis {name} mitgezählt)."""
    return len(_cols(text, size))


def _wrap(text, max_w, size):
    """Zeilen, die höchstens max_w Punkte breit sind (an Leerzeichen umbrechen)."""
    lines = []
    for raw in str(text).split("\n"):
        words = raw.split(" ")
        line = ""
        for w in words:
            cand = w if not line else line + " " + w
            if text_width(cand, size) <= max_w:
                line = cand
                continue
            if line:
                lines.append(line)
            while text_width(w, size) > max_w and len(w) > 1:
                k = len(w)
                while k > 1 and text_width(w[:k], size) > max_w:
                    k -= 1
                lines.append(w[:k])
                w = w[k:]
            line = w
        lines.append(line)
    return lines


# ================================================================ Text
def print(*values, sep=" ", size=1):
    """Text ausgeben wie in Thonny: Zeile für Zeile, ist das OLED voll,
    rutscht alles nach oben. size=2: doppelt so groß."""
    scr = _scr()
    size = _check_size(size)
    if scr is None or size is None:
        return False
    cv = scr.canvas
    lh = 8 * size
    for line in _wrap(sep.join(str(v) for v in values), cv.w, size):
        if lh > cv.h:
            break
        if scr.row + lh > cv.h:
            k = scr.row + lh - cv.h
            cv.scroll_pages((k + 7) // 8)
            scr.row -= ((k + 7) // 8) * 8
        cv.fill_rect(0, scr.row, cv.w, lh, 0)
        cv.blit(0, scr.row, _cols(line, size), lh)
        scr.row += lh
    return _done(scr)


def print_line(row, text="", align="left", size=1, display=None, invert=False):
    """Eine Zeile neu schreiben (der Rest der Zeile wird gelöscht).
    row: 0 = oben (bei size=1 gibt es 8 Zeilen: 0 bis 7, bei size=2: 0 bis 3)
    align: "left", "center" oder "right"
    display: 1 = nur linkes OLED, 2 = nur rechtes (weglassen = ganze Breite)"""
    scr = _scr()
    size = _check_size(size)
    if scr is None or size is None:
        return False
    reg = _region(scr, display)
    if reg is None:
        return False
    x0, w = reg
    cv = scr.canvas
    lh = 8 * size
    rows = cv.h // lh
    if not isinstance(row, int) or row < 0 or row >= rows:
        return _report("Zeile {} gibt es nicht. Bei size={} gehen die Zeilen 0 bis {}."
                      .format(row, size, rows - 1))
    if align not in ("left", "center", "right"):
        return _report('align muss "left", "center" oder "right" sein.')
    cols = _cols(text, size)[:w]
    if align == "center":
        x = x0 + (w - len(cols)) // 2
    elif align == "right":
        x = x0 + w - len(cols)
    else:
        x = x0
    y = row * lh
    cv.fill_rect(x0, y, w, lh, 1 if invert else 0)
    cv.blit(x, y, cols, lh, invert=invert)
    return _done(scr)


def print_at(x, y, text, size=1, display=None, invert=False):
    """Text an eine Stelle in PUNKTEN schreiben (x nach rechts, y nach unten).
    x=None: waagrecht in die Mitte, y=None: senkrecht in die Mitte.
    Bei zwei OLEDs geht x von 0 bis 255 (rechtes OLED ab 128).
    Mehrere Zeilen mit "\\n". Der Hintergrund des Textes wird gelöscht."""
    scr = _scr()
    size = _check_size(size)
    if scr is None or size is None:
        return False
    reg = _region(scr, display)
    if reg is None:
        return False
    x0, w = reg
    cv = scr.canvas
    lh = 8 * size
    lines = str(text).split("\n")
    if y is None:
        y = (cv.h - lh * len(lines)) // 2
    for i, line in enumerate(lines):
        cols = _cols(line, size)
        xx = x0 + ((w - len(cols)) // 2 if x is None else int(x))
        yy = int(y) + i * lh
        cv.blit(xx, yy, cols, lh, invert=invert)
    return _done(scr)


def clear(display=None):
    """Alles löschen (oder nur display=1 / display=2)."""
    scr = _scr()
    if scr is None:
        return False
    if display is None:
        scr.canvas.clear()
        scr.row = 0
    else:
        reg = _region(scr, display)
        if reg is None:
            return False
        scr.canvas.fill_rect(reg[0], 0, reg[1], scr.canvas.h, 0)
    return _done(scr)


# ================================================================ Emojis
def emoji(name, x=None, y=None, size=None, display=None, invert=False):
    """Emoji zeichnen. Ohne x/y: genau in die Mitte – bei zwei OLEDs also
    halb aufs linke, halb aufs rechte OLED.
    size: Größe in Punkten (weglassen = so hoch wie das OLED, also 64)
    x, y: linke obere Ecke in Punkten
    display: 1 = Mitte des linken OLEDs, 2 = Mitte des rechten
    Alle Namen: oled.emojis()"""
    scr = _scr()
    if scr is None:
        return False
    if not _em.exists(name):
        return _report(_unknown(name))
    cv = scr.canvas
    if size is None:
        size = cv.h
    try:
        size = int(size)
    except (TypeError, ValueError):
        size = 0
    if size < 8 or size > 128:
        return _report("size muss zwischen 8 und 128 liegen (z. B. 16, 32, 48, 64).")
    reg = _region(scr, display)
    if reg is None:
        return False
    x0, w = reg
    xx = x0 + (w - size) // 2 if x is None else int(x)
    yy = (cv.h - size) // 2 if y is None else int(y)
    cv.blit(xx, yy, _em.render(name, size), size, invert=invert)
    return _done(scr)


def _unknown(name):
    text = "Emoji '{}' gibt es nicht.".format(name)
    try:
        from ..hilfe import similar
        s = similar(_em.norm(name), list(_em.ORDER) + list(_em.ALIASES))
        if s:
            text += " Meintest du: {} ?".format(", ".join(s[:3]))
    except Exception:
        pass
    return text + "\nAlle Namen: oled.emojis()"


def emojis(show=True):
    """Alle Emoji-Namen. show=True: auch in der Kommandozeile anzeigen."""
    if show:
        _out("Smileys:  " + ", ".join(_em.SMILEYS))
        _out("Symbole:  " + ", ".join(_em.SYMBOLS))
        _out('Benutzen: oled.emoji("herz")  oder im Text: oled.print("Hallo {herz}")')
    return list(_em.ORDER)


def emoji_demo(pause_ms=1500, names=None):
    """Alle Emojis nacheinander mit Namen zeigen – zum Aussuchen."""
    scr = _scr()
    if scr is None:
        return False
    cv = scr.canvas
    for n in (names or _em.ORDER):
        old = scr.auto
        scr.auto = False
        clear()
        if cv.w >= 2 * WIDTH:
            emoji(n)
            print_at(0, 0, n)
        else:
            s = min(cv.h, 48)
            emoji(n, cv.w - s, (cv.h - s) // 2, s)
            print_at(0, (cv.h - 8) // 2, n)
        scr.auto = old
        show()
        _wait(pause_ms)
    return True


def _wait(ms):
    """Warten; Melodien von lcdlib.sound und die Tasten laufen dabei weiter."""
    start = timing.ticks_ms()
    while True:
        state.buttons.update()
        left = int(ms) - timing.ticks_diff(timing.ticks_ms(), start)
        if left <= 0:
            return
        timing.sleep_ms(min(10, left))


# ================================================================ Lauftext
_RICHTUNG = {"links": "links", "left": "links", "rechts": "rechts", "right": "rechts",
             "hoch": "hoch", "oben": "hoch", "up": "hoch", "nach_oben": "hoch",
             "runter": "runter", "unten": "runter", "down": "runter", "nach_unten": "runter"}


def _richtung(r):
    k = _RICHTUNG.get(str(r).strip().lower().replace(" ", "_"))
    if k is None:
        _report('richtung="{}" gibt es nicht. Möglich: "links", "rechts", "hoch", "runter".'
                .format(r))
    return k


def _zahl(v, name, lo, hi, beispiel):
    """Ganze Zahl prüfen, sonst Meldung und None."""
    try:
        if isinstance(v, bool):
            raise ValueError
        v = int(v)
    except (TypeError, ValueError):
        _report("{} muss eine Zahl sein, z. B. {}.".format(name, beispiel))
        return None
    if v < lo or v > hi:
        _report("{} muss zwischen {} und {} liegen (bekommen: {}).".format(name, lo, hi, v))
        return None
    return v


def _lauf_waagrecht(scr, x0, w, y, cols, h, loops, speed_ms, step, invert, nach_rechts):
    """Spalten (h Punkte hoch) waagrecht durch den Bereich laufen lassen."""
    cv = scr.canvas
    n = len(cols)
    full = (1 << h) - 1
    for _ in range(loops):
        off = -n if nach_rechts else w     # Position der ersten Spalte
        while True:
            t0 = timing.ticks_ms()
            for i in range(w):
                k = i - off
                bits = cols[k] if 0 <= k < n else 0
                cv.column(x0 + i, y, (bits ^ full) if invert else bits, h, _COPY)
            scr.show()
            if (nach_rechts and off >= w) or (not nach_rechts and off <= -n):
                break                       # ganz hinaus gelaufen
            off = min(off + step, w) if nach_rechts else max(off - step, -n)
            _wait(max(0, speed_ms - timing.ticks_diff(timing.ticks_ms(), t0)))


def _lauf_senkrecht(scr, x0, w, teile, hoehe, loops, speed_ms, step, invert, nach_oben):
    """teile: [(x_versatz, y_versatz, spalten, h)] als Block senkrecht laufen lassen."""
    cv = scr.canvas
    for _ in range(loops):
        top = cv.h if nach_oben else -hoehe
        while True:
            t0 = timing.ticks_ms()
            cv.fill_rect(x0, 0, w, cv.h, 1 if invert else 0)
            for dx, dy, cols, h in teile:
                cv.blit(x0 + dx, top + dy, cols[:max(0, w - dx)], h, invert=invert)
            scr.show()
            if (nach_oben and top <= -hoehe) or (not nach_oben and top >= cv.h):
                break
            top = max(top - step, -hoehe) if nach_oben else min(top + step, cv.h)
            _wait(max(0, speed_ms - timing.ticks_diff(timing.ticks_ms(), t0)))


def scroll_text(text, y=None, size=2, loops=1, speed_ms=20, step=2, display=None,
                invert=False, richtung="links"):
    """Lauftext – bei zwei OLEDs über BEIDE hinweg.
    Emojis gehen auch: oled.scroll_text("Gewonnen {pokal} {herz}")
    richtung: "links" (Standard, von rechts nach links), "rechts",
              "hoch" (von unten nach oben, wie ein Abspann) oder "runter"
    y: obere Kante in Punkten (weglassen = Mitte); size: 1 bis 8 (Standard 2)
    loops: wie oft durchlaufen; speed_ms: Wartezeit pro Schritt;
    step: Punkte pro Schritt (größer = schneller)"""
    scr = _scr()
    size = _check_size(size)
    if scr is None or size is None:
        return False
    r = _richtung(richtung)
    loops = _zahl(loops, "loops", 1, 1000, "loops=2")
    step = _zahl(step, "step", 1, 128, "step=2")
    speed_ms = _zahl(speed_ms, "speed_ms", 0, 10000, "speed_ms=20")
    if r is None or loops is None or step is None or speed_ms is None:
        return False
    reg = _region(scr, display)
    if reg is None:
        return False
    x0, w = reg
    cv = scr.canvas
    h = 8 * size
    if h > cv.h:
        return _report("size={} ist zu groß für ein {} Punkte hohes OLED.".format(size, cv.h))
    if r in ("hoch", "runter"):
        teile = []
        for i, line in enumerate(_wrap(text, w, size)):
            cols = _cols(line, size)
            teile.append(((w - len(cols)) // 2, i * h, cols, h))
        _lauf_senkrecht(scr, x0, w, teile, len(teile) * h, loops, speed_ms, step, invert,
                        r == "hoch")
        return True
    if y is None:
        y = (cv.h - h) // 2
    _lauf_waagrecht(scr, x0, w, int(y), _cols(text, size), h, loops, speed_ms, step,
                    invert, r == "rechts")
    return True


lauftext = scroll_text      # deutscher Name


def hin_und_her(text, mal=2, size=2, y=None, speed_ms=20, step=2, display=None, invert=False):
    """Text wandert hin und her (wie ein Ball, der an den Rändern abprallt).
    Ist der Text breiter als die Fläche, wird er hin und her geschoben, damit
    man alles lesen kann. Bei zwei OLEDs über beide hinweg."""
    scr = _scr()
    size = _check_size(size)
    if scr is None or size is None:
        return False
    mal = _zahl(mal, "mal", 1, 1000, "mal=2")
    step = _zahl(step, "step", 1, 128, "step=2")
    speed_ms = _zahl(speed_ms, "speed_ms", 0, 10000, "speed_ms=20")
    if mal is None or step is None or speed_ms is None:
        return False
    reg = _region(scr, display)
    if reg is None:
        return False
    x0, w = reg
    cv = scr.canvas
    h = 8 * size
    if h > cv.h:
        return _report("size={} ist zu groß für ein {} Punkte hohes OLED.".format(size, cv.h))
    if y is None:
        y = (cv.h - h) // 2
    y = int(y)
    cols = _cols(text, size)
    n = len(cols)
    lo, hi = (0, w - n) if n <= w else (w - n, 0)
    full = (1 << h) - 1

    def zeichne(pos):
        for i in range(w):
            k = i - pos
            bits = cols[k] if 0 <= k < n else 0
            cv.column(x0 + i, y, (bits ^ full) if invert else bits, h, _COPY)
        scr.show()

    pos = lo
    for _ in range(mal):
        for ziel, d in ((hi, step), (lo, -step)):
            while True:
                t0 = timing.ticks_ms()
                zeichne(pos)
                if pos == ziel:
                    break
                pos = min(pos + d, ziel) if d > 0 else max(pos + d, ziel)
                _wait(max(0, speed_ms - timing.ticks_diff(timing.ticks_ms(), t0)))
    return True


# ================================================================ Emojis bewegen
def _emoji_groesse(scr, size, standard=None):
    cv = scr.canvas
    if size is None:
        return standard or cv.h
    return _zahl(size, "size", 8, 128, "size=32")


def emoji_lauf(name, richtung="rechts", size=None, y=None, loops=1, speed_ms=20, step=2,
               display=None, invert=False):
    """Emoji läuft über das OLED – bei zwei OLEDs über BEIDE hinweg.
    richtung: "rechts" (Standard), "links", "hoch" oder "runter"
    size: Größe in Punkten (weglassen = so hoch wie das OLED)
    Beispiel: oled.emoji_lauf("herz", size=32)"""
    scr = _scr()
    if scr is None:
        return False
    if not _em.exists(name):
        return _report(_unknown(name))
    size = _emoji_groesse(scr, size)
    r = _richtung(richtung)
    loops = _zahl(loops, "loops", 1, 1000, "loops=2")
    step = _zahl(step, "step", 1, 128, "step=2")
    speed_ms = _zahl(speed_ms, "speed_ms", 0, 10000, "speed_ms=20")
    if None in (size, r, loops, step, speed_ms):
        return False
    cv = scr.canvas
    if size > cv.h:
        return _report("size={} ist zu groß: das OLED ist nur {} Punkte hoch.".format(size, cv.h))
    reg = _region(scr, display)
    if reg is None:
        return False
    x0, w = reg
    cols = _em.render(name, size)
    if r in ("hoch", "runter"):
        _lauf_senkrecht(scr, x0, w, [((w - size) // 2, 0, cols, size)], size, loops,
                        speed_ms, step, invert, r == "hoch")
        return True
    yy = (cv.h - size) // 2 if y is None else int(y)
    _lauf_waagrecht(scr, x0, w, yy, cols, size, loops, speed_ms, step, invert, r == "rechts")
    return True


emoji_laufen = emoji_lauf


def _emoji_bild(scr, name, size, xx, yy, box, invert=False):
    """Bereich box=(x, y, w, h) löschen und Emoji bei (xx, yy) zeichnen."""
    cv = scr.canvas
    bx, by, bw, bh = box
    cv.fill_rect(bx, by, bw, bh, 1 if invert else 0)
    cv.blit(xx, yy, _em.render(name, size), size, invert=invert)
    scr.show()


def _box(scr, x0, w, cx, cy, half_w, half_h):
    cv = scr.canvas
    bx = max(x0, cx - half_w)
    by = max(0, cy - half_h)
    return (bx, by, min(x0 + w, cx + half_w) - bx, min(cv.h, cy + half_h) - by)


def huepfen(name, mal=3, size=None, hoehe=None, display=None, speed_ms=30):
    """Emoji hüpft auf und ab (mal = wie oft).
    hoehe: Sprunghöhe in Punkten (weglassen = automatisch)"""
    scr = _scr()
    if scr is None:
        return False
    if not _em.exists(name):
        return _report(_unknown(name))
    cv = scr.canvas
    mal = _zahl(mal, "mal", 1, 1000, "mal=3")
    speed_ms = _zahl(speed_ms, "speed_ms", 0, 10000, "speed_ms=30")
    if mal is None or speed_ms is None:
        return False
    if hoehe is not None:
        hoehe = _zahl(hoehe, "hoehe", 1, cv.h, "hoehe=10")
        if hoehe is None:
            return False
    if size is None:
        size = (cv.h * 3) // 4 if hoehe is None else max(8, cv.h - hoehe)
    else:
        size = _zahl(size, "size", 8, cv.h, "size=32")
        if size is None:
            return False
    if hoehe is None:
        hoehe = max(1, cv.h - size)
    reg = _region(scr, display)
    if reg is None:
        return False
    x0, w = reg
    xx = x0 + (w - size) // 2
    unten = cv.h - size
    box = (xx, 0, size, cv.h)
    schritte = 10
    for _ in range(mal):
        for i in range(schritte + 1):
            t0 = timing.ticks_ms()
            t = i / schritte
            yy = unten - int(4 * hoehe * t * (1 - t) + 0.5)
            _emoji_bild(scr, name, size, xx, yy, box)
            _wait(max(0, speed_ms - timing.ticks_diff(timing.ticks_ms(), t0)))
    return True


def wackeln(name, mal=3, size=None, display=None, speed_ms=80):
    """Emoji wackelt hin und her (z. B. "wütend" oder "nein")."""
    scr = _scr()
    if scr is None:
        return False
    if not _em.exists(name):
        return _report(_unknown(name))
    cv = scr.canvas
    mal = _zahl(mal, "mal", 1, 1000, "mal=3")
    speed_ms = _zahl(speed_ms, "speed_ms", 0, 10000, "speed_ms=80")
    size = _emoji_groesse(scr, size)
    if None in (mal, speed_ms, size):
        return False
    reg = _region(scr, display)
    if reg is None:
        return False
    x0, w = reg
    weit = max(2, size // 10)
    cx = x0 + w // 2
    yy = (cv.h - size) // 2
    box = _box(scr, x0, w, cx, cv.h // 2, size // 2 + weit, size // 2 + 1)
    for _ in range(mal):
        for d in (-weit, weit):
            _emoji_bild(scr, name, size, cx - size // 2 + d, yy, box)
            _wait(speed_ms)
    _emoji_bild(scr, name, size, cx - size // 2, yy, box)
    return True


# ================================================================ Animationen
def animationen(show=True):
    """Alle Namen der fertigen Animationen (oled.animation("...")).
    show=True: auch in der Kommandozeile anzeigen."""
    names = list(_em.ANIMATIONS)
    if show:
        _out("Animationen: " + ", ".join(names))
        _out('Benutzen: oled.animation("weinen")  oder  oled.animation("kneifen", mal=3)')
    return names


def _anim_unknown(name):
    text = "Animation '{}' gibt es nicht.".format(name)
    try:
        from ..hilfe import similar
        s = similar(_em.anim_norm(name), list(_em.ANIMATIONS) + list(_em.ANIM_ALIASES))
        if s:
            text += " Meintest du: {} ?".format(", ".join(s[:3]))
    except Exception:
        pass
    return text + "\nAlle Namen: oled.animationen()"


def animation(name, mal=1, size=None, x=None, y=None, display=None, tempo=100):
    """Fertige Smiley-Animation abspielen (wartet, bis sie fertig ist).
    Namen: oled.animationen() – z. B. "blinzeln", "zwinkern", "kneifen"
    (Augen zusammenkneifen), "weinen" (Tränen laufen), "lachen", "schlafen",
    "verliebt", "herz" (Herzschlag), "wütend", "überrascht", "nicken" ...
    mal: wie oft; size: Größe in Punkten (weglassen = so groß wie möglich)
    display: 1 = linkes, 2 = rechtes OLED (weglassen = Mitte)
    tempo: 100 = normal, 200 = doppelt so schnell, 50 = halb so schnell"""
    scr = _scr()
    if scr is None:
        return False
    key = _em.anim_norm(name)
    steps = _em.ANIMATIONS.get(key)
    if steps is None:
        return _report(_anim_unknown(name))
    cv = scr.canvas
    mal = _zahl(mal, "mal", 1, 1000, "mal=3")
    tempo = _zahl(tempo, "tempo", 10, 1000, "tempo=100")
    if mal is None or tempo is None:
        return False
    pad_x = max(abs(s[2]) for s in steps)        # Prozent
    pad_y = max(abs(s[3]) for s in steps)
    if size is None:
        size = int(cv.h * 100 / (100 + 2 * pad_y))
    else:
        size = _zahl(size, "size", 8, 128, "size=48")
        if size is None:
            return False
    reg = _region(scr, display)
    if reg is None:
        return False
    x0, w = reg
    cx = x0 + w // 2 if x is None else int(x) + size // 2
    cy = cv.h // 2 if y is None else int(y) + size // 2
    px = size * pad_x // 100 + 1
    py = size * pad_y // 100 + 1
    box = _box(scr, x0, w, cx, cy, size // 2 + px + 1, size // 2 + py + 1)
    for _ in range(mal):
        for bild, ms, dx, dy, groesse in steps:
            s2 = max(8, size * groesse // 100)
            xx = cx - s2 // 2 + size * dx // 100
            yy = cy - s2 // 2 + size * dy // 100
            _emoji_bild(scr, bild, s2, xx, yy, box)
            _wait(ms * 100 // tempo)
    return True


anim = animation


# ================================================================ Blinken
def blinken(mal=3, ms=300):
    """Das ganze Bild blinkt (aus – an), z. B. um auf etwas aufmerksam zu machen."""
    scr = _scr()
    if scr is None:
        return False
    mal = _zahl(mal, "mal", 1, 1000, "mal=3")
    ms = _zahl(ms, "ms", 10, 10000, "ms=300")
    if mal is None or ms is None:
        return False
    for _ in range(mal):
        off()
        _wait(ms)
        on()
        _wait(ms)
    return True


# ================================================================ Zeichnen (optional)
def pixel(x, y, color=1):
    """Einen Punkt setzen (color=1) oder löschen (color=0)."""
    scr = _scr()
    if scr is None:
        return False
    scr.canvas.pixel(int(x), int(y), color)
    return _done(scr)


def get_pixel(x, y):
    """1, wenn der Punkt leuchtet, sonst 0."""
    scr = _scr()
    return scr.canvas.get(int(x), int(y)) if scr else 0


def line(x0, y0, x1, y1, color=1):
    """Linie von (x0, y0) nach (x1, y1)."""
    scr = _scr()
    if scr is None:
        return False
    scr.canvas.line(int(x0), int(y0), int(x1), int(y1), color)
    return _done(scr)


def rect(x, y, w, h, fill=False, color=1):
    """Rechteck (fill=True: gefüllt; color=0 löscht den Bereich)."""
    scr = _scr()
    if scr is None:
        return False
    if fill:
        scr.canvas.fill_rect(int(x), int(y), int(w), int(h), color)
    else:
        scr.canvas.rect(int(x), int(y), int(w), int(h), color)
    return _done(scr)


def circle(x, y, r, fill=False, color=1):
    """Kreis um (x, y) mit Radius r (fill=True: gefüllt)."""
    scr = _scr()
    if scr is None:
        return False
    scr.canvas.circle(int(x), int(y), int(r), color, fill)
    return _done(scr)


# ================================================================ Einstellungen
def show():
    """Gezeichnetes anzeigen (nur nötig nach oled.auto_show(False))."""
    scr = _scr()
    return scr.show() if scr else False


def auto_show(on=True):
    """False: erst alles zeichnen, dann mit oled.show() auf einmal zeigen
    (schneller, kein Flackern bei vielen Befehlen hintereinander)."""
    scr = _scr()
    if scr is None:
        return False
    scr.auto = bool(on)
    return _done(scr) if on else True


def _all(fn):
    scr = _scr()
    if scr is None:
        return False
    ok = True
    for d, _ in scr.displays:
        ok = fn(d) and ok
    return ok


def contrast(value):
    """Helligkeit 0 (dunkel) bis 255 (hell)."""
    return _all(lambda d: d.contrast(value))


def invert(on=True):
    """True: dunkle Schrift auf hellem Grund."""
    return _all(lambda d: d.invert(on))


def flip(on=True):
    """True: Bild um 180° drehen (OLED steht auf dem Kopf)."""
    return _all(lambda d: d.flip(on))


def on():
    """OLED wieder einschalten."""
    return _all(lambda d: d.on())


def off():
    """OLED ausschalten (Bild bleibt gespeichert, oled.on() zeigt es wieder)."""
    return _all(lambda d: d.off())


def width():
    """Breite in Punkten: 128 (ein OLED) oder 256 (zwei OLEDs)."""
    scr = _scr()
    return scr.canvas.w if scr else 0


def height():
    """Höhe in Punkten: 64 (oder 32)."""
    scr = _scr()
    return scr.canvas.h if scr else 0


def count():
    """Anzahl der OLEDs (0, 1 oder 2)."""
    scr = _scr()
    return len(scr.displays) if scr else 0


def info():
    """Zeigt, welche OLEDs gefunden wurden."""
    scr = _scr()
    if scr is None:
        _out("Kein OLED aktiv.")
        return False
    for d, ox in scr.displays:
        _out("{}: Adresse 0x{:02X}, {} {}x{}, x = {} bis {}".format(
            d.name, d.address, d.chip, d.width, d.height, ox, ox + d.width - 1))
    _out("Fläche: {} x {} Punkte".format(scr.canvas.w, scr.canvas.h))
    return True
