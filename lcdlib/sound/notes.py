# lcdlib/sound/notes.py
# Noten, Melodien und eingebaute Töne -> Liste von (Frequenz in Hz, Dauer in ms).
# Frequenz 0 bedeutet Pause.
#
# Einfache Notenschrift (Leerzeichen oder Komma trennen die Noten):
#   "C4 E4 G4 C5:2"     Note + Oktave, nach ":" der Notenwert
#                       (1 = ganze, 2 = halbe, 4 = Viertel (Standard), 8, 16, 32)
#   "C#4 Eb4"           Kreuz (#) und b
#   "H4" = "B4"         deutsches H und englisches B sind derselbe Ton
#   "G4:4."             Punkt verlängert um die Hälfte
#   "P:4" oder "-:4"    Pause
#   "440:8"             direkt eine Frequenz in Hz
#
# Klingeltöne im RTTTL-Format (wie bei alten Handys) werden erkannt:
#   "Name:d=4,o=5,b=120:8c,8e,8g,2c6"

_SEMI = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "H": 11, "B": 11}
_VALUES = (1, 2, 4, 8, 16, 32)

# Eingebaute Töne: (Hz, ms), 0 = Pause. Alle selbst komponiert.
EFFECTS = {
    "piep": [(1000, 100)],
    "klick": [(2400, 6)],
    "taste": [(1600, 12)],
    "ok": [(1319, 60), (1760, 90)],
    "fehler": [(196, 160), (0, 40), (165, 260)],
    "warnung": [(880, 120), (0, 70), (880, 120)],
    "start": [(523, 70), (659, 70), (784, 70), (1047, 140)],
    "fertig": [(784, 90), (1047, 180)],
    "aus": [(784, 90), (523, 160)],
    "alarm": [(880, 180), (660, 180), (880, 180), (660, 180)],
}


def midi_to_hz(n):
    """MIDI-Notennummer -> Frequenz (69 = A4 = 440 Hz)."""
    return 440.0 * 2 ** ((n - 69) / 12)


def note_hz(name, octave=4):
    """Notenname ("C", "C#", "Eb", "H" ...) und Oktave -> Frequenz in Hz."""
    name = name.strip()
    if not name:
        raise ValueError(name)
    base = name[0].upper()
    if base not in _SEMI:
        raise ValueError(name)
    semi = _SEMI[base]
    for c in name[1:]:
        if c == "#":
            semi += 1
        elif c in "b":
            semi -= 1
        else:
            raise ValueError(name)
    return midi_to_hz(12 * (int(octave) + 1) + semi)


def _length(value, tempo):
    """Notenwert (4 = Viertel, "4." = punktierte Viertel) -> ms."""
    dotted = value.endswith(".")
    if dotted:
        value = value[:-1]
    v = int(value)
    if v not in _VALUES:
        raise ValueError(value)
    ms = 60000 * 4 // (tempo * v)
    if dotted:
        ms = ms * 3 // 2
    return ms


def _token(tok, tempo):
    if ":" in tok:
        head, val = tok.split(":", 1)
    else:
        head, val = tok, "4"
    ms = _length(val, tempo)
    head = head.strip()
    if head in ("P", "p", "-", "_"):
        return (0, ms)
    if head.replace(".", "").isdigit():
        return (int(float(head)), ms)
    # Note: Buchstabe, Vorzeichen, Oktave (Standard 4)
    i = len(head)
    while i > 0 and head[i - 1].isdigit():
        i -= 1
    name, octv = head[:i], head[i:]
    return (int(round(note_hz(name, int(octv) if octv else 4))), ms)


def is_rtttl(text):
    parts = text.split(":")
    return len(parts) == 3 and ("=" in parts[1] or parts[1].strip() == "")


def parse_rtttl(text):
    """RTTTL-Klingelton -> [(Hz, ms), ...]."""
    _, head, body = text.split(":")
    d, o, b = 4, 6, 63
    for item in head.replace(" ", "").split(","):
        if not item:
            continue
        k, v = item.split("=")
        k = k.lower()
        if k == "d":
            d = int(v)
        elif k == "o":
            o = int(v)
        elif k == "b":
            b = int(v)
        else:
            raise ValueError(item)
    out = []
    for raw in body.replace(" ", "").split(","):
        if not raw:
            continue
        t = raw.lower()
        i = 0
        while i < len(t) and t[i].isdigit():
            i += 1
        dur = int(t[:i]) if i else d
        if dur not in _VALUES:
            raise ValueError(raw)
        if i >= len(t):
            raise ValueError(raw)
        letter = t[i]
        i += 1
        sharp = i < len(t) and t[i] == "#"
        if sharp:
            i += 1
        dotted = False
        if i < len(t) and t[i] == ".":
            dotted = True
            i += 1
        octv = o
        if i < len(t) and t[i].isdigit():
            octv = int(t[i])
            i += 1
        if i < len(t) and t[i] == ".":
            dotted = True
            i += 1
        if i != len(t):
            raise ValueError(raw)
        ms = 60000 * 4 // (b * dur)
        if dotted:
            ms = ms * 3 // 2
        if letter == "p":
            out.append((0, ms))
        else:
            hz = note_hz(letter.upper() + ("#" if sharp else ""), octv)
            out.append((int(round(hz)), ms))
    return out


def parse(text, tempo=120):
    """Melodie (Notenschrift oder RTTTL) -> [(Hz, ms), ...].
    Wirft ValueError mit dem fehlerhaften Teil."""
    if isinstance(text, (list, tuple)):
        out = []
        for item in text:
            hz, ms = item
            out.append((int(hz), int(ms)))
        return out
    text = str(text)
    if is_rtttl(text):
        return parse_rtttl(text)
    tempo = int(tempo)
    if tempo <= 0:
        raise ValueError("tempo")
    out = []
    for tok in text.replace(",", " ").split():
        out.append(_token(tok, tempo))
    if not out:
        raise ValueError(text)
    return out


def effect(name):
    """Eingebauten Ton nach Namen holen (Kopie der Liste) oder None."""
    seq = EFFECTS.get(str(name).lower())
    return list(seq) if seq else None


def total_ms(seq):
    return sum(ms for _, ms in seq)
