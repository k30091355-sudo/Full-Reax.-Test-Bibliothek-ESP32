# lcdlib/hilfe.py – Fehlermeldungen auf Deutsch erklären
#
#   lcdlib.run(An, globals())     statt  An()   am Ende des Programms
#
# Stürzt das Programm ab, steht danach in der Kommandozeile (Thonny unten):
#   wo der Fehler ist (Zeile + Funktion), was er bedeutet und was man
#   ändern muss – bei Tippfehlern mit „Meintest du …?“.
#
#   text = lcdlib.explain(fehler, globals())    nur den Text holen
#
# Das Modul wird erst bei einem Fehler geladen (kostet sonst keinen RAM)
# und braucht nichts außer sys – der KI-Support benutzt es auch am PC.

import sys

LINE = "=" * 52

# Häufige Namen und woher sie kommen (für fehlende imports)
IMPORTS = {
    "sleep": "from time import sleep",
    "sleep_ms": "from time import sleep_ms",
    "ticks_ms": "from time import ticks_ms",
    "ticks_diff": "from time import ticks_diff",
    "time": "import time",
    "Pin": "from machine import Pin",
    "PWM": "from machine import PWM",
    "I2C": "from machine import I2C",
    "ADC": "from machine import ADC",
    "machine": "import machine",
    "randint": "from random import randint",
    "random": "import random",
    "json": "import json",
    "gc": "import gc",
    "os": "import os",
    "math": "import math",
    "lcdlib": "import lcdlib",
    "tone": "from lcdlib import tone",
    "noTone": "from lcdlib import noTone",
    "sound": "from lcdlib import sound",
    "piezo": "from lcdlib import piezo",
    "rtc": "from lcdlib import rtc",
    "sd": "from lcdlib import sd",
}

# Regeln: (Kennung, Fehlerarten, Textteile, Beispiel, Bedeutung, Lösungen)
#   Fehlerarten: Namen der Ausnahme (leer = alle)
#   Textteile:   Liste von Alternativen; jede Alternative ist ein Tupel von
#                Textstücken, die ALLE (klein geschrieben) vorkommen müssen
#   {name} {n} {m} werden aus der Meldung gefüllt (erster Name in '…',
#   erste und zweite Zahl).
RULES = [
    ("lcd", ("LCDError",), [()],
     "LCDError: LCD ERROR: Adresse 0x27 nicht gefunden.",
     "Die Bibliothek meldet ein Problem – der Text der Meldung sagt, was los ist.",
     ["Den Text nach „LCD ERROR:“ lesen, dort steht die Lösung.",
      "Geht es um das LCD: USB ziehen, SDA → GPIO 21, SCL → GPIO 22, GND, VCC prüfen.",
      "Adresse unbekannt? lcdlib.scan_i2c() in der Kommandozeile eingeben."]),

    ("lokal", ("NameError", "UnboundLocalError"),
     [("referenced before assignment",), ("cannot access local variable",)],
     "NameError: local variable referenced before assignment",
     "Die Funktion gibt einer Variablen einen neuen Wert (x = …), liest sie "
     "aber schon vorher. Darum hält Python sie für eine lokale Variable.",
     ["Ganz oben in die Funktion (direkt unter def) schreiben: global {name}",
      "Bei mehreren Variablen: global A, B, C",
      "In MicroPython steht der Name nicht in der Meldung – in der genannten "
      "Zeile nachsehen, welche Variable gelesen wird."]),

    ("name", ("NameError",), [("name",)],
     "NameError: name 'Zeit' isn't defined",
     "Python kennt den Namen „{name}“ nicht.",
     ["Tippfehler? Groß-/Kleinschreibung zählt (Zeit ≠ zeit).",
      "Variable oder Funktion erst WEITER UNTEN angelegt? Dann muss sie vor dem "
      "Aufruf stehen (def … oben, Aufruf ganz unten).",
      "Variable nur in einer anderen Funktion angelegt? Als Wert übergeben "
      "(f({name}) / def f({name}):) oder dort global {name} schreiben.",
      "Kommt der Name aus einer Bibliothek? Dann fehlt oben der import."]),

    ("zu_wenig", ("TypeError",),
     [("positional argument", "but", "given"), ("missing", "required")],
     "TypeError: function takes 1 positional arguments but 0 were given",
     "Beim Aufruf einer Funktion stimmt die Anzahl der Werte in den Klammern "
     "nicht.",
     ["In der genannten Zeile den Aufruf suchen und so viele Werte in die "
      "Klammern schreiben, wie bei def … in den Klammern stehen.",
      "Oft steht noch ein alter Aufruf ohne Werte im Programm: mit Strg+F "
      "nach dem Funktionsnamen suchen.",
      "Funktionen für Menüs (menu.add(\"Text\", Funktion)) dürfen keine Werte "
      "brauchen – def Funktion(): mit leeren Klammern."]),

    ("keyword", ("TypeError",),
     [("unexpected keyword",), ("extra keyword",), ("got an unexpected",)],
     "TypeError: unexpected keyword argument 'secnds'",
     "Ein Name vor einem = in den Klammern ist falsch geschrieben oder gibt es "
     "bei diesem Befehl nicht: „{name}“.",
     ["Schreibweise prüfen, z. B. seconds= statt secnds=.",
      "In docs/BEFEHLE.md nachsehen, welche Namen der Befehl kennt."]),

    ("no_keyword", ("TypeError",), [("doesn't take keyword",), ("takes no keyword",)],
     "TypeError: function doesn't take keyword arguments",
     "Dieser Befehl will die Werte ohne Namen (ohne name=).",
     ["Die Werte nur in der richtigen Reihenfolge schreiben: f(5) statt f(wert=5)."]),

    ("none_rechnen", ("TypeError",),
     [("nonetype", "unsupported"), ("nonetype", "not supported"),
      ("can't convert nonetype",), ("must be", "not 'nonetype'"),
      ("must be", "not nonetype")],
     "TypeError: unsupported types for __add__: 'int', 'NoneType'",
     "Eine Variable ist None (= „kein Wert“), damit kann man nicht rechnen "
     "oder vergleichen.",
     ["menu.run() gibt bei „Zurück“ None zurück – danach prüfen: "
      "if wert is None: return",
      "Eine Funktion ohne return liefert None – return wert ergänzen.",
      "laden(\"Name\") ohne gespeicherten Wert? Standardwert angeben: "
      "laden(\"Name\", 0)"]),

    ("text_zahl", ("TypeError",),
     [("can't convert", "to str"), ("can only concatenate",),
      ("unsupported types for __add__", "str"), ("unsupported operand type(s) for +", "str"),
      ("must be str, not",)],
     "TypeError: can't convert 'int' object to str implicitly",
     "Text und Zahl werden mit + zusammengefügt – das geht nicht direkt.",
     ["Zahl in Text umwandeln: \"Zeit: \" + str(zeit)",
      "Oder einfacher mit f-String: f\"Zeit: {{zeit}} ms\"",
      "Soll gerechnet werden, den Text in eine Zahl umwandeln: int(text)"]),

    ("vergleich", ("TypeError",),
     [("unsupported types for __", ), ("not supported between",),
      ("unsupported operand",)],
     "TypeError: unsupported types for __lt__: 'str', 'int'",
     "Zwei Werte passen für diese Rechnung oder diesen Vergleich nicht "
     "zusammen (z. B. Text und Zahl).",
     ["Mit print(type(a), type(b)) nachsehen, was die Variablen enthalten.",
      "Text in Zahl umwandeln: int(text) – Zahl in Text: str(zahl)."]),

    ("aufruf", ("TypeError",), [("isn't callable",), ("is not callable",)],
     "TypeError: 'int' object isn't callable",
     "Hinter etwas, das keine Funktion ist, stehen Klammern ().",
     ["Heißt eine Variable genauso wie eine Funktion (z. B. Zeit = 5 und "
      "Zeit())? Dann eins umbenennen.",
      "Bei menu.add(\"Text\", Funktion) die Funktion OHNE Klammern übergeben.",
      "Rechnen: 2*(3+4) statt 2(3+4)."]),

    ("index_typ", ("TypeError",), [("subscriptable",)],
     "TypeError: 'NoneType' object isn't subscriptable",
     "Eckige Klammern [ ] bei etwas, das keine Liste/kein Text/kein Dict ist.",
     ["Ist es None? Dann hat eine Funktion nichts zurückgegeben (return fehlt).",
      "Mit print(variable) nachsehen, was drin steht."]),

    ("iterierbar", ("TypeError",), [("isn't iterable",), ("is not iterable",)],
     "TypeError: 'int' object isn't iterable",
     "for … in … braucht eine Liste oder range(), keine einzelne Zahl.",
     ["Statt for i in 5: schreiben: for i in range(5):"]),

    ("len", ("TypeError",), [("has no len",)],
     "TypeError: object of type 'int' has no len()",
     "len() geht nur bei Text und Listen, nicht bei Zahlen.",
     ["Länge einer Zahl als Text: len(str(zahl))"]),

    ("zuweisung", ("TypeError",), [("support item assignment",)],
     "TypeError: 'str' object doesn't support item assignment",
     "Einzelne Zeichen eines Textes (oder Einträge eines Tupels) kann man "
     "nicht ändern.",
     ["Einen neuen Text bauen: text = text[:3] + \"X\" + text[4:]",
      "Für änderbare Werte eine Liste [ ] statt eines Tupels ( ) benutzen."]),

    ("attr_modul", ("AttributeError",),
     [("'module' object has no attribute",), ("module '",)],
     "AttributeError: 'module' object has no attribute 'crdits'",
     "Den Befehl „{name}“ gibt es in der Bibliothek nicht.",
     ["Schreibweise prüfen (siehe docs/BEFEHLE.md).",
      "Neuer Befehl? Dann ist auf dem ESP32 noch die alte lcdlib – den Ordner "
      "lcdlib neu hochladen."]),

    ("attr_none", ("AttributeError",), [("nonetype",)],
     "AttributeError: 'NoneType' object has no attribute 'value'",
     "Vor dem Punkt steht etwas, das None ist (kein Wert).",
     ["Wurde die Variable wirklich angelegt (z. B. RK = Pin(14, Pin.IN))?",
      "Gibt die Funktion davor mit return etwas zurück?"]),

    ("attr", ("AttributeError",), [()],
     "AttributeError: 'Pin' object has no attribute 'valeu'",
     "Hinter dem Punkt steht ein Befehl, den dieses Ding nicht kennt: „{name}“.",
     ["Schreibweise prüfen, z. B. RK.value() statt RK.valeu().",
      "Mit print(type(variable)) nachsehen, was die Variable ist."]),

    ("import_machine", ("ImportError", "ModuleNotFoundError"), [("machine",)],
     "ImportError: no module named 'machine'",
     "Das Programm läuft am PC statt auf dem ESP32.",
     ["In Thonny unten rechts „MicroPython (ESP32)“ auswählen, dann STOP und ▶."]),

    ("import_lcdlib", ("ImportError", "ModuleNotFoundError"), [("lcdlib",)],
     "ImportError: no module named 'lcdlib'",
     "Die Bibliothek (oder ein Teil davon) ist nicht auf dem ESP32.",
     ["In Thonny links den Ordner lcdlib anklicken → Rechtsklick → "
      "„Hochladen nach /“ (ganzer Ordner, auch Unterordner).",
      "Unten bei „MicroPython device“ muss danach der Ordner lcdlib stehen."]),

    ("import_name", ("ImportError",), [("can't import name",), ("cannot import name",)],
     "ImportError: can't import name 'credits'",
     "„{name}“ gibt es in diesem Modul nicht.",
     ["Schreibweise prüfen.",
      "Neuer Befehl? Dann ist auf dem ESP32 noch die alte lcdlib – neu hochladen."]),

    ("import", ("ImportError", "ModuleNotFoundError"), [()],
     "ImportError: no module named 'requests'",
     "Das Modul „{name}“ gibt es auf dem ESP32 nicht.",
     ["Schreibweise prüfen. Viele PC-Module (z. B. requests) gibt es in "
      "MicroPython nicht oder unter anderem Namen."]),

    ("int_text", ("ValueError",),
     [("invalid syntax for integer",), ("invalid literal for int",),
      ("could not convert string",), ("invalid syntax for number",)],
     "ValueError: invalid syntax for integer with base 10",
     "int() oder float() bekommt einen Text, der keine Zahl ist (z. B. \"\" "
     "oder \"12a\").",
     ["Vorher prüfen: if text.isdigit(): zahl = int(text)",
      "Mit print(repr(text)) nachsehen, was genau im Text steht."]),

    ("pin", ("ValueError",), [("pin",)],
     "ValueError: invalid pin",
     "Diese GPIO-Nummer gibt es nicht oder sie ist nicht erlaubt.",
     ["ESP32: GPIO 0–39 benutzen, NICHT 6–11 (Flash).",
      "GPIO 34–39 können nur lesen (keine LED, kein Ton, kein Pull-up)."]),

    ("entpacken", ("ValueError",), [("unpack",), ("need more than",)],
     "ValueError: too many values to unpack",
     "Links vom = stehen mehr oder weniger Variablen, als rechts Werte kommen.",
     ["Anzahl angleichen, z. B. a, b = 1, 2"]),

    ("mathe", ("ValueError",), [("math domain",)],
     "ValueError: math domain error",
     "Eine Rechnung ist mathematisch nicht erlaubt (z. B. Wurzel aus einer "
     "negativen Zahl).",
     ["Werte vor der Rechnung mit print() prüfen."]),

    ("null", ("ZeroDivisionError",), [()],
     "ZeroDivisionError: divide by zero",
     "Es wird durch 0 geteilt (z. B. Summe // Versuche mit Versuche = 0).",
     ["Vorher prüfen: if Versuche == 0: ergebnis = 0  else: ergebnis = summe // Versuche"]),

    ("index", ("IndexError",), [()],
     "IndexError: list index out of range",
     "Die Liste (oder der Text) hat weniger Einträge als die Nummer in [ ].",
     ["Zählen beginnt bei 0: das erste Element ist liste[0], das letzte liste[-1].",
      "Vorher prüfen: if i < len(liste):"]),

    ("key", ("KeyError",), [()],
     "KeyError: 'Signal'",
     "Im Dictionary (z. B. aus einer JSON-Datei) gibt es den Eintrag {name} nicht.",
     ["Mit Standardwert lesen: daten.get(\"Signal\", 1)",
      "Schreibweise des Namens prüfen.",
      "Steht der Name in geschweiften Klammern in einem Text mit .format()? Dann "
      ".format(name=wert) schreiben – oder bei einem OLED-Emoji die Klammern doppelt "
      "schreiben (siehe docs/OLED.md)."]),

    ("datei", ("OSError",), [("enoent",), ("errno 2]",), ("no such file",)],
     "OSError: [Errno 2] ENOENT",
     "Die Datei oder der Ordner existiert nicht.",
     ["Dateiname und Ordner prüfen (Groß-/Kleinschreibung).",
      "Beim ersten Start gibt es die Datei noch nicht: mit try/except OSError "
      "abfangen (siehe speichern/laden)."]),

    ("i2c_weg", ("OSError",), [("enodev",), ("errno 19]",)],
     "OSError: [Errno 19] ENODEV",
     "Ein I²C-Gerät (LCD, Uhr) antwortet nicht.",
     ["Kabel prüfen: SDA → GPIO 21, SCL → GPIO 22, GND, VCC (Wackelkontakt?).",
      "lcdlib.scan_i2c() zeigt, welche Geräte gefunden werden."]),

    ("timeout", ("OSError",), [("etimedout",), ("errno 116]",), ("errno 110]",), ("timed out",)],
     "OSError: [Errno 116] ETIMEDOUT",
     "Zeitüberschreitung: ein Gerät (I²C) oder der PC (WLAN) antwortet nicht.",
     ["I²C: Kabel prüfen, Kabel kürzer machen, lcdlib.init(..., i2c_retries=5).",
      "WLAN: Ist der PC-Empfänger gestartet? Stimmt die IP-Adresse?"]),

    ("eio", ("OSError",), [("eio",), ("errno 5]",)],
     "OSError: [Errno 5] EIO",
     "Übertragungsfehler auf dem I²C-Bus (meist Wackelkontakt).",
     ["Kabel fest stecken, Steckbrett-Kontakte prüfen.",
      "lcdlib.init(..., i2c_retries=5) versucht es mehrmals."]),

    ("voll", ("OSError",), [("enospc",), ("errno 28]",)],
     "OSError: [Errno 28] ENOSPC",
     "Der Speicher (Flash oder SD-Karte) ist voll.",
     ["Alte Dateien löschen (Thonny: Rechtsklick → Löschen)."]),

    ("wlan_ram", ("OSError", "RuntimeError"), [("wifi", "memory"), ("enomem",), ("errno 12]",)],
     "OSError: WiFi Out of Memory",
     "Zu wenig RAM (oft beim Starten von WLAN).",
     ["WLAN ganz am Anfang des Programms starten (bevor viel geladen ist).",
      "Nicht benutzte imports entfernen, vorher import gc und gc.collect()."]),

    ("netz", ("OSError",),
     [("econnrefused",), ("errno 111]",), ("ehostunreach",), ("errno 113]",),
      ("econnreset",), ("errno 104]",), ("connection",)],
     "OSError: [Errno 113] EHOSTUNREACH",
     "Die Verbindung zum PC (WLAN) klappt nicht.",
     ["Ist der Empfänger am PC gestartet? Gleiche IP-Adresse und gleicher Port?",
      "Sind ESP32 und PC im selben WLAN? Firewall am PC erlauben."]),

    ("ram", ("MemoryError",), [()],
     "MemoryError: memory allocation failed, allocating 472 bytes",
     "Der Arbeitsspeicher (RAM) des ESP32 ist voll.",
     ["Nicht benutzte imports entfernen (z. B. WLAN, SD-Karte).",
      "Ganz oben: import gc und gc.collect() – mit print(gc.mem_free()) messen.",
      "Große Listen kleiner machen oder in Dateien speichern."]),

    ("rekursion", ("RuntimeError", "RecursionError"), [("recursion",)],
     "RuntimeError: maximum recursion depth exceeded",
     "Eine Funktion ruft sich immer wieder selbst (oder Hauptmenü()) auf, bis "
     "der Speicher voll ist.",
     ["Zurück zum Menü mit return – NICHT Hauptmenü() aufrufen.",
      "Wiederholen mit while True: … statt die eigene Funktion erneut aufzurufen.",
      "Im Traceback steht dieselbe Funktion oft viele Male hintereinander – "
      "dort suchen."]),

    ("stopp", ("KeyboardInterrupt",), [()],
     "KeyboardInterrupt",
     "Das Programm wurde mit STOP (oder Strg+C) beendet – das ist kein Fehler.",
     ["Nichts zu tun. Zum Neustarten ▶ drücken."]),

    ("einrueckung", ("IndentationError",), [()],
     "IndentationError: unexpected indent",
     "Die Einrückung (Leerzeichen am Zeilenanfang) stimmt nicht.",
     ["Pro Ebene genau 4 Leerzeichen; alles unter def/if/while/for eine Ebene tiefer.",
      "Keine Tabs mit Leerzeichen mischen.",
      "In Thonny: Zeilen markieren, Tab = weiter rein, Umschalt+Tab = raus."]),

    ("break", ("SyntaxError",), [("outside loop",)],
     "SyntaxError: 'break'/'continue' outside loop",
     "break oder continue steht nicht in einer while- oder for-Schleife.",
     ["Fehlt die Zeile while True: darüber?",
      "Sind die Zeilen darunter weiter eingerückt als while?",
      "Aus einer Funktion geht man mit return, nicht mit break."]),

    ("return", ("SyntaxError",), [("outside function",)],
     "SyntaxError: 'return' outside function",
     "return steht nicht in einer Funktion (nicht eingerückt unter def).",
     ["Einrückung prüfen: return muss unter def … eingerückt sein."]),

    ("global", ("SyntaxError",), [("global",)],
     "SyntaxError: identifier redefined as global",
     "global steht zu spät in der Funktion.",
     ["global … muss die ERSTE Zeile direkt unter def sein."]),

    ("syntax", ("SyntaxError",), [()],
     "SyntaxError: invalid syntax",
     "Python versteht die Zeile nicht – meist ein kleiner Tippfehler. Oft ist "
     "der Fehler in der Zeile DAVOR.",
     ["Doppelpunkt am Ende von if/elif/else/def/while/for vergessen?",
      "Klammer ( oder Anführungszeichen \" nicht geschlossen (auch eine Zeile davor)?",
      "Im if == statt = schreiben; and/or statt &&/||.",
      "Doppelt eingefügter Code (z. B. zwei def-Zeilen übereinander)?"]),

    ("zu_gross", ("OverflowError",), [()],
     "OverflowError: overflow converting long int to machine word",
     "Eine Zahl ist zu groß für diesen Befehl.",
     ["Kleinere Zahl benutzen (z. B. als „sehr groß“-Startwert 999999)."]),

    ("unicode", ("UnicodeError", "UnicodeDecodeError", "UnicodeEncodeError"), [()],
     "UnicodeError",
     "Ein Sonderzeichen kann nicht gelesen oder geschrieben werden.",
     ["Datei als UTF-8 speichern; Umlaute im Dateinamen vermeiden."]),
]

# Allgemeine Erklärung, falls keine Regel passt
GENERAL = {
    "TypeError": "Ein Wert hat die falsche Art (Zahl, Text, Liste, None …) für diesen Befehl.",
    "ValueError": "Der Wert hat die richtige Art, aber einen unpassenden Inhalt.",
    "AttributeError": "Hinter dem Punkt steht ein Befehl, den es dort nicht gibt.",
    "OSError": "Problem mit Hardware, Datei oder WLAN.",
    "RuntimeError": "Beim Ausführen ist etwas schiefgegangen.",
    "NotImplementedError": "Diese Funktion gibt es auf diesem Gerät nicht.",
    "AssertionError": "Eine Prüfung (assert) ist fehlgeschlagen.",
}


# ================================================================ Text
def _names(msg):
    """Alle Namen in '…' aus der Meldung."""
    out = []
    i = msg.find("'")
    while i >= 0:
        j = msg.find("'", i + 1)
        if j < 0:
            break
        out.append(msg[i + 1:j])
        i = msg.find("'", j + 1)
    return out


def _numbers(msg):
    out, cur = [], ""
    for ch in msg + " ":
        if ch.isdigit():
            cur += ch
        elif cur:
            out.append(cur)
            cur = ""
    return out


def _matches(rule, kind, low):
    if rule[1] and kind not in rule[1]:
        return False
    for alt in rule[2]:
        ok = True
        for part in alt:
            if part not in low:
                ok = False
                break
        if ok:
            return True
    return False


def find_rule(kind, msg):
    """Passende Regel zu Fehlerart und Meldung (oder None)."""
    low = msg.lower()
    for rule in RULES:
        if _matches(rule, kind, low):
            return rule
    return None


def _fill(text, name, n, m):
    return text.replace("{name}", name).replace("{n}", n).replace("{m}", m) \
               .replace("{{", "{").replace("}}", "}")


def _distance(a, b):
    """Tippfehler-Abstand: einfügen, löschen, ersetzen, zwei Buchstaben
    vertauschen (ie ↔ ei) zählt je 1. Klein und ohne Bibliotheken."""
    if abs(len(a) - len(b)) > 2:
        return 9
    pp = None
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if pp is not None and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], pp[j - 2] + 1)
        pp, prev = prev, cur
    return prev[-1]


def similar(name, candidates, limit=3):
    """Ähnliche Namen (für „Meintest du …?“)."""
    if not name:
        return []
    low = name.lower()
    found = []
    for c in candidates:
        if not isinstance(c, str) or c == name or c.startswith("__"):
            continue
        cl = c.lower()
        if cl == low:
            d = 0
        elif len(name) >= 3:
            d = _distance(low, cl)
            if d > _max_abstand(len(name)):
                continue
        else:
            continue
        found.append((d, c))
    found.sort()
    if found and found[0][0] >= 3:
        # bei vielen Tippfehlern nur die besten (sonst kommt Unsinn dazu)
        found = [f for f in found if f[0] == found[0][0]]
    return [c for d, c in found[:limit]]


def _max_abstand(n):
    """Wie viele Tippfehler bei einem Namen der Länge n noch erlaubt sind."""
    if n < 5:
        return 1
    if n < 8:
        return 2
    if n < 12:
        return 3
    return n // 3


def explain_text(kind, msg, names=None):
    """Erklärung als Liste von Zeilen: Bedeutung und Lösungen.
    kind = Name der Fehlerart (z. B. "TypeError"), msg = Meldungstext."""
    msg = str(msg)
    rule = find_rule(kind, msg)
    found = _names(msg)
    nums = _numbers(msg)
    name = found[-1] if (kind == "AttributeError" and found) else (found[0] if found else "…")
    if not found and rule is not None and rule[0] in ("key", "import_name", "import"):
        word = msg.strip().split(" ")[-1] if msg.strip() else ""
        name = word or "…"           # MicroPython schreibt manche Namen ohne '…'
    n = nums[0] if nums else "?"
    m = nums[1] if len(nums) > 1 else "?"
    lines = []
    if rule is None:
        lines.append("Bedeutet: " + GENERAL.get(kind, "Das Programm ist an dieser Stelle abgebrochen."))
        lines.append("So behebst du es:")
        lines.append("  1. Die genannte Zeile genau ansehen; Werte mit print() prüfen.")
        lines.append("  2. Fehlermeldung in den KI-Support einfügen.")
        return lines
    lines.append("Bedeutet: " + _fill(rule[4], name, n, m))
    lines.append("So behebst du es:")
    for i, fix in enumerate(rule[5]):
        lines.append("  {}. {}".format(i + 1, _fill(fix, name, n, m)))
    # Extras: Anzahl der Werte, fehlender import, Meintest du …
    if rule[0] == "zu_wenig" and "given" in msg and len(nums) >= 2:
        lines.insert(1, "          Sie braucht {}, bekommen hat sie {}.".format(n, m))
    elif rule[0] == "zu_wenig" and "missing" in msg and found:
        lines.insert(1, "          Es fehlt der Wert für: " + ", ".join(found))
    if rule[0] == "name" and name in IMPORTS:
        lines.append("  → Oben ins Programm schreiben: " + IMPORTS[name])
    if rule[0] in ("name", "attr_modul", "attr", "keyword", "import_name") and name != "…":
        cands = list(names or [])
        if rule[0] in ("attr_modul", "import_name"):
            lib = sys.modules.get("lcdlib")
            if lib is not None:
                cands += dir(lib)
        if rule[0] == "name":
            cands += list(IMPORTS)
        sim = similar(name, cands)
        if sim:
            lines.append("  → Meintest du: " + ", ".join(sim) + " ?")
    return lines


# ================================================================ Traceback
def _traceback_text(e):
    try:
        import io
        buf = io.StringIO()
        sys.print_exception(e, buf)          # MicroPython
        return buf.getvalue()
    except AttributeError:
        import traceback                     # PC (CPython)
        return "".join(traceback.format_exception(type(e), e, e.__traceback__))


def frames(text):
    """Stellen aus dem Traceback: Liste von (Datei, Zeile, Funktion)."""
    out = []
    for line in text.split("\n"):
        line = line.strip()
        if not line.startswith("File \"") or ", line " not in line:
            continue
        q = line.find("\"", 6)
        f = line[6:q]
        rest = line[q + 1:]
        num = ""
        for ch in rest[rest.find(", line ") + 7:]:
            if not ch.isdigit():
                break
            num += ch
        func = rest[rest.find(", in ") + 5:] if ", in " in rest else ""
        out.append((f, int(num) if num else 0, func))
    return out


def _in_lib(path):
    p = path.replace("\\", "/")
    return "/lcdlib/" in p or p.startswith("lcdlib/")


def where(text):
    """Wichtigste Stelle: letzte Zeile in DEINEM Programm (nicht in lcdlib).
    Gibt (Datei, Zeile, Funktion, in_lcdlib) oder None zurück."""
    fr = frames(text)
    if not fr:
        return None
    own = [x for x in fr if not _in_lib(x[0])]
    best = own[-1] if own else fr[-1]
    return (best[0], best[1], best[2], _in_lib(fr[-1][0]) and bool(own))


def _code_line(path, number):
    if not path or path.startswith("<") or number <= 0:
        return None
    try:
        with open(path) as f:
            for i, line in enumerate(f):
                if i + 1 == number:
                    return line.rstrip()
    except Exception:
        return None
    return None


def _recursion_func(text):
    """Funktion, die sich bei Rekursion am häufigsten wiederholt."""
    count = {}
    for f, n, func in frames(text):
        if not _in_lib(f):
            count[func] = count.get(func, 0) + 1
    best = None
    for func, c in count.items():
        if c >= 3 and (best is None or c > count[best]):
            best = func
    return best


def explain(e, names=None, tb=None):
    """Kompletten Hilfetext zu einer Ausnahme e zurückgeben."""
    kind = type(e).__name__
    msg = str(e)
    if kind == "LCDError" and msg.startswith("LCD ERROR: "):
        msg = msg[11:]
    text = tb if tb is not None else _traceback_text(e)
    out = [LINE, "FEHLER-HILFE (lcdlib)"]
    pos = where(text)
    if pos:
        f, num, func, lib = pos
        s = "Wo:   Zeile {}".format(num)
        if func and func != "<module>":
            s += ", in {}".format(func)
        if f and not f.startswith("<"):
            s += "  ({})".format(f.replace("\\", "/").split("/")[-1])
        out.append(s)
        code = _code_line(f, num)
        if code:
            out.append("      " + code.strip())
        if lib:
            out.append("      (der Fehler entsteht in lcdlib – die Ursache ist")
            out.append("       meist dein Aufruf in dieser Zeile)")
    out.append("Was:  {}: {}".format(kind, msg) if msg else "Was:  " + kind)
    out += explain_text(kind, msg, names)
    if kind in ("RuntimeError", "RecursionError") and "recursion" in msg.lower():
        func = _recursion_func(text)
        if func:
            out.append("  → Wiederholt sich: {} – dort nach dem Selbst-Aufruf suchen.".format(func))
    out.append("Mehr Hilfe: docs/FEHLER.md oder KI-Support (Meldung einfügen).")
    out.append(LINE)
    return "\n".join(out)


# ================================================================ Start
def _stop_sound():
    snd = sys.modules.get("lcdlib.sound")
    if snd is not None:
        try:
            snd.stop()
        except Exception:
            pass
    pz = sys.modules.get("lcdlib.piezo")
    if pz is not None:
        try:
            pz.aus()
        except Exception:
            pass


def _show_on_lcd(e, text):
    lib = sys.modules.get("lcdlib.state")
    lcd = getattr(lib, "lcd", None) if lib else None
    if lcd is None or getattr(lcd, "missing", False):
        return
    try:
        pos = where(text)
        lcd.clear()
        lcd.print_at(0, 0, "FEHLER"[:lcd.cols])
        if pos:
            lcd.print_at(0, 1, ("Zeile {}".format(pos[1]))[:lcd.cols])
        if lcd.rows > 2:
            lcd.print_at(0, 2, type(e).__name__[:lcd.cols])
            lcd.print_at(0, 3, "Details: Thonny"[:lcd.cols])
    except Exception:
        pass


def crash(e, names=None):
    """Nach einem Absturz: Ton aus, Traceback + Erklärung ausgeben, LCD-Hinweis."""
    _stop_sound()
    text = _traceback_text(e)
    print(text.rstrip())
    try:
        print(explain(e, names, text))
    except MemoryError:
        print("Zu wenig RAM für die Fehler-Hilfe. Siehe docs/FEHLER.md.")
    _show_on_lcd(e, text)


def run(main, names=None):
    """main() starten; bei einem Absturz verständlich erklären.
    names: globals() übergeben, dann gibt es Vorschläge bei Tippfehlern."""
    try:
        return main()
    except KeyboardInterrupt:
        _stop_sound()
        print("Programm gestoppt (STOP / Strg+C).")
    except Exception as e:
        crash(e, names)
    return None
