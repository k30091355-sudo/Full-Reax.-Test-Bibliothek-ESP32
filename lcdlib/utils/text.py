# lcdlib/utils/text.py
# Textfunktionen für feste Zeichenbreiten.
# Hinweis: MicroPython kennt str.ljust()/rjust() nicht – deshalb eigene
# Funktionen. Jedes Zeichen (auch Ä, Ö, Ü) belegt genau eine LCD-Zelle.


def to_text(value):
    if isinstance(value, str):
        return value
    return str(value)


def pad_right(text, width):
    """Text links ausrichten und mit Leerzeichen auf 'width' auffüllen."""
    text = to_text(text)[:width]
    return text + " " * (width - len(text))


def pad_left(text, width):
    """Text rechts ausrichten."""
    text = to_text(text)[:width]
    return " " * (width - len(text)) + text


def center(text, width):
    """Text zentrieren."""
    text = to_text(text)[:width]
    left = (width - len(text)) // 2
    return " " * left + text + " " * (width - len(text) - left)


def align(text, width, how="left"):
    """how: "left", "right" oder "center"."""
    if how == "right":
        return pad_left(text, width)
    if how == "center":
        return center(text, width)
    return pad_right(text, width)


def truncate(text, width, ellipsis=""):
    """Text abschneiden. Optional mit Endzeichen (z. B. '~')."""
    text = to_text(text)
    if len(text) <= width:
        return text
    if ellipsis and width > len(ellipsis):
        return text[: width - len(ellipsis)] + ellipsis
    return text[:width]


def wrap(text, width):
    """Text wortweise umbrechen. Gibt eine Liste von Zeilen zurück.
    Zu lange Wörter werden hart getrennt. '\\n' erzwingt einen Umbruch."""
    lines = []
    for para in to_text(text).split("\n"):
        line = ""
        for word in para.split(" "):
            while len(word) > width:
                if line:
                    lines.append(line)
                    line = ""
                lines.append(word[:width])
                word = word[width:]
            if not line:
                line = word
            elif len(line) + 1 + len(word) <= width:
                line += " " + word
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def format_number(value, decimals=None, width=None, align_to="right"):
    """Zahl formatieren. decimals=None: wie sie ist."""
    if decimals is not None and isinstance(value, (int, float)):
        s = ("{:." + str(int(decimals)) + "f}").format(value)
    else:
        s = to_text(value)
    if width:
        s = align(s, width, align_to)
    return s
