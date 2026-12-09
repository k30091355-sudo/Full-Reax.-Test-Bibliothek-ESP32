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
      "Adresse unbekannt? lcdlib.scan_i2c() in der Kommandozeile eingeben.",
      "Läuft alles, aber das LCD zeigt nichts (oder nur Kästchen)? Kontrast am "
      "blauen Poti hinten auf dem LCD drehen."]),

    ("lokal", ("NameError", "UnboundLocalError"),
     [("referenced before assignment",), ("cannot access local variable",)],
     "NameError: local variable referenced before assignment",
     "Die Funktion gibt einer Variablen einen neuen Wert (x = …), liest sie "
     "aber schon vorher. Darum hält Python sie für eine lokale Variable.",
     ["Ganz oben in die Funktion (direkt unter def) schreiben: global {name}",
      "Bei mehreren Variablen: global A, B, C",
      "In MicroPython steht der Name nicht in der Meldung – in der genannten "
      "Zeile nachsehen, welche Variable gelesen wird."]),

    ("name", ("NameError",), [()],
     "NameError: name 'Zeit' isn't defined",
     "Python kennt den Namen „{name}“ nicht.",
     ["Tippfehler? Groß-/Kleinschreibung zählt (Zeit ≠ zeit).",
      "Variable oder Funktion erst WEITER UNTEN angelegt? Dann muss sie vor dem "
      "Aufruf stehen (def … oben, Aufruf ganz unten).",
      "Variable nur in einer anderen Funktion angelegt? Als Wert übergeben "
      "(f({name}) / def f({name}):) oder dort global {name} schreiben.",
      "Kommt der Name aus einer Bibliothek? Dann fehlt oben der import."]),

    ("zu_wenig", ("TypeError",),
     [("positional argument", "but", "given"), ("missing", "required"),
      ("expected at most",), ("expected at least",), ("extra positional",),
      ("argument num/types mismatch",), ("takes exactly",), ("takes at most",),
      ("takes at least",)],
     "TypeError: function takes 1 positional arguments but 0 were given",
     "Beim Aufruf einer Funktion stimmt die Anzahl der Werte in den Klammern "
     "nicht.",
     ["In der genannten Zeile den Aufruf suchen und so viele Werte in die "
      "Klammern schreiben, wie bei def … in den Klammern stehen.",
      "Oft steht noch ein alter Aufruf ohne Werte im Programm: mit Strg+F "
      "nach dem Funktionsnamen suchen.",
      "Funktionen für Menüs (menu.add(\"Text\", Funktion)) dürfen keine Werte "
      "brauchen – def Funktion(): mit leeren Klammern.",
      "In einer Klasse zählt MicroPython self mit: def f(self, a) braucht beim "
      "Aufruf obj.f(1) nur EINEN Wert. Fehlt self bei def, kommt dieser Fehler auch."]),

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
      ("must be str, not",), ("can't convert str to",), ("for __abs__: 'str'",),
      ("bad operand type", "'str'"), ("str doesn't define",),
      ("real number is required, not str",), ("must be real number, not str",)],
     "TypeError: can't convert 'int' object to str implicitly",
     "Text und Zahl werden mit + zusammengefügt – das geht nicht direkt.",
     ["Zahl in Text umwandeln: \"Zeit: \" + str(zeit)",
      "Oder einfacher mit f-String: f\"Zeit: {{zeit}} ms\"",
      "Soll gerechnet werden, den Text in eine Zahl umwandeln: int(text)"]),

    ("float_int", ("TypeError",),
     [("can't convert float to int",), ("'float' object cannot be interpreted",),
      ("'float' object can't be interpreted",), ("float' object", "integer")],
     "TypeError: can't convert float to int",
     "Hier ist nur eine ganze Zahl erlaubt, aber der Wert ist eine Kommazahl "
     "(z. B. 2.5). Das passiert oft nach einer Rechnung mit / .",
     ["Mit // statt / teilen: mitte = breite // 2",
      "Oder umwandeln: int(wert) bzw. round(wert)",
      "Typisch bei range(), Pin-Nummern, Spalte/Zeile auf dem LCD und sleep_ms()."]),

    ("hash", ("TypeError",), [("unhashable",), ("__hash__",)],
     "TypeError: unsupported type for __hash__: 'list'",
     "Eine Liste [ ] (oder ein Dict) wird als Schlüssel im Dictionary oder als "
     "Eintrag in einem Set benutzt – das geht nicht.",
     ["Als Schlüssel einen Text, eine Zahl oder ein Tupel ( ) benutzen: "
      "daten[(1, 2)] statt daten[[1, 2]]."]),

    ("puffer", ("TypeError",),
     [("buffer protocol",), ("bytes-like object",), ("string argument without an encoding",),
      ("object with buffer",)],
     "TypeError: object with buffer protocol required",
     "Dieser Befehl (z. B. i2c.writeto, uart.write, Datei im Binärmodus) will "
     "Bytes, keine Zahl und keinen normalen Text.",
     ["Text in Bytes: \"Hallo\".encode() oder b\"Hallo\"",
      "Einzelne Zahl in Bytes: bytes([wert])"]),

    ("rechnen", ("TypeError",),
     [("__mul__",), ("__sub__",), ("__truediv__",), ("__floordiv__",), ("__mod__",),
      ("__pow__",), ("__add__",), ("__neg__",), ("__abs__",), ("__invert__",),
      ("unsupported operand",), ("can't multiply sequence",), ("bad operand type",)],
     "TypeError: unsupported types for __mul__: 'str', 'str'",
     "Mit diesen zwei Werten kann man so nicht rechnen (z. B. Text * Text, "
     "Liste - Liste oder Rechnen mit einer Liste).",
     ["Mit print(type(a), type(b)) nachsehen, was die Variablen enthalten.",
      "Text in Zahl umwandeln: int(text) – Zahl in Text: str(zahl).",
      "Text darf man nur mit einer ganzen Zahl malnehmen: \"-\" * 20"]),

    ("vergleich", ("TypeError",),
     [("unsupported types for __", ), ("not supported between",)],
     "TypeError: unsupported types for __lt__: 'str', 'int'",
     "Zwei Werte kann man so nicht vergleichen (< > <= >=), z. B. Text und Zahl.",
     ["Mit print(type(a), type(b)) nachsehen, was die Variablen enthalten.",
      "Text in Zahl umwandeln: int(text) – Zahl in Text: str(zahl).",
      "Kommt ein Wert aus input() oder einer Datei, ist er ein Text: int(wert)."]),

    ("umwandeln", ("TypeError",), [("can't convert",), ("argument must be",),
                                   ("must be a string",), ("must be int",)],
     "TypeError: can't convert list to int",
     "Ein Wert hat die falsche Art und kann nicht in die gewünschte Art "
     "umgewandelt werden (z. B. eine Liste in eine Zahl).",
     ["Mit print(type(wert), wert) nachsehen, was wirklich drin steht.",
      "Bei einer Liste einen Eintrag nehmen: int(liste[0])."]),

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

    ("attr_funktion", ("AttributeError",),
     [("'function' object",), ("'bound_method' object",), ("'method' object",),
      ("'builtin_function_or_method' object",)],
     "AttributeError: 'function' object has no attribute 'value'",
     "Vor dem Punkt steht eine Funktion, kein Ding mit Befehlen. Meist fehlen "
     "die Klammern () beim Aufruf.",
     ["Klammern ergänzen: messen().wert statt messen.wert",
      "Heißt eine Variable genauso wie eine Funktion? Dann eins umbenennen."]),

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

    ("nicht_drin", ("ValueError",),
     [("not in sequence",), ("not in list",), ("substring not found",), ("x not in",)],
     "ValueError: object not in sequence",
     "liste.remove(x), liste.index(x) oder text.index(x) suchen etwas, das gar "
     "nicht drin ist.",
     ["Vorher prüfen: if x in liste: liste.remove(x)",
      "Bei Text: text.find(x) gibt -1 zurück statt abzustürzen."]),

    ("leer", ("ValueError",), [("empty sequence",), ("argument is empty",),
                               ("iterable argument is empty",)],
     "ValueError: arg is an empty sequence",
     "max(), min() oder ähnliches bekommt eine LEERE Liste.",
     ["Vorher prüfen: if zeiten: beste = min(zeiten)",
      "Oder mit Standardwert: min(zeiten, default=0) (geht nicht in MicroPython "
      "– dort mit if prüfen)."]),

    ("lib_deutsch", ("ValueError", "TypeError", "IndexError"),
     [(" muss ",), ("unbekannt",), ("fehlt",), ("nur ",), ("keine ",), ("ä",), ("ö",),
      ("ü",)],
     "ValueError: Tempo muss eine Zahl sein, z. B. 120",
     "Die Meldung kommt von lcdlib und sagt schon auf Deutsch, was falsch ist.",
     ["Den Text der Meldung lesen und den Wert in der genannten Zeile anpassen.",
      "Erlaubte Werte stehen in docs/BEFEHLE.md beim Befehl."]),

    ("pwm_freq", ("ValueError",), [("freq",)],
     "ValueError: frequency must be from 1Hz to 40MHz",
     "Die Frequenz (Tonhöhe bzw. PWM-Takt) ist zu klein, zu groß oder 0.",
     ["Für Töne 20–20000 Hz benutzen, z. B. 440. Kein Ton: Lautstärke 0 oder "
      "noTone() statt Frequenz 0.",
      "Kommt die Zahl aus einer Rechnung? Mit print() prüfen."]),

    ("bus_weg", ("ValueError",), [("doesn't exist",), ("does not exist",), ("invalid id",),
                                  ("bad id",)],
     "ValueError: I2C(3) doesn't exist",
     "Diese Bus-Nummer (I2C, UART, Timer …) gibt es auf dem ESP32 nicht.",
     ["ESP32: I2C(0) oder I2C(1), UART(1) oder UART(2), Timer(0) bis Timer(3)."]),

    ("pin", ("ValueError",), [("pin",)],
     "ValueError: invalid pin",
     "Diese GPIO-Nummer gibt es nicht oder sie ist nicht erlaubt.",
     ["ESP32: GPIO 0–39 benutzen, NICHT 6–11 (Flash).",
      "GPIO 34–39 können nur lesen (keine LED, kein Ton, kein Pull-up)."]),

    ("entpacken", ("ValueError",), [("unpack",), ("need more than",)],
     "ValueError: too many values to unpack",
     "Links vom = stehen mehr oder weniger Variablen, als rechts Werte kommen.",
     ["Anzahl angleichen, z. B. a, b = 1, 2"]),

    ("bereich", ("ValueError",),
     [("must be from",), ("must be between",), ("out of range",), ("not in range",),
      ("must be >=",), ("must be <=",), ("zero step",), ("must not be zero",),
      ("must be in range",), ("too big",), ("too large",), ("negative",)],
     "ValueError: chr() arg not in range(0x110000)",
     "Ein Wert liegt außerhalb des erlaubten Bereichs (zu groß, zu klein, "
     "negativ oder 0).",
     ["Den Wert in der genannten Zeile mit print() ausgeben.",
      "Erlaubte Werte stehen meist in der Meldung (from … to …)."]),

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
      "Vorher prüfen: if i < len(liste):",
      "Bei text.format(…): so viele Werte angeben, wie Platzhalter (geschweifte "
      "Klammern) im Text stehen."]),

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
      ("errno 118]",),
      ("econnreset",), ("errno 104]",), ("connection",)],
     "OSError: [Errno 113] EHOSTUNREACH",
     "Die Verbindung zum PC (WLAN) klappt nicht.",
     ["Ist der Empfänger am PC gestartet? Gleiche IP-Adresse und gleicher Port?",
      "Sind ESP32 und PC im selben WLAN? Firewall am PC erlauben."]),

    ("dns", ("OSError",), [("errno -202]",), ("errno -2]",), ("getaddrinfo",),
                           ("name or service",), ("name resolution",)],
     "OSError: -202",
     "Der Name eines Servers/PCs kann nicht gefunden werden – meist ist das "
     "WLAN nicht (mehr) verbunden.",
     ["Erst prüfen: wlan.isconnected() muss True sein.",
      "Statt eines Namens die IP-Adresse des PCs benutzen (z. B. \"192.168.1.20\")."]),

    ("nicht_verbunden", ("OSError",), [("enotconn",), ("errno 128]",), ("errno 107]",),
                                       ("ebadf",), ("errno 9]",), ("econnaborted",),
                                       ("einprogress",), ("errno 119]",), ("ealready",)],
     "OSError: [Errno 128] ENOTCONN",
     "Die WLAN-Verbindung (Socket) ist nicht offen oder wurde schon geschlossen.",
     ["Erst verbinden (s.connect(...)), dann senden – und nach close() nicht "
      "mehr benutzen.",
      "Bei lcdlib.transfer: Empfänger am PC starten, dann neu verbinden."]),

    ("besetzt", ("OSError",), [("eaddrinuse",), ("errno 112]",), ("errno 98]",),
                               ("ebusy",), ("errno 16]",), ("eagain",), ("errno 11]",)],
     "OSError: [Errno 112] EADDRINUSE",
     "Das Gerät oder der Anschluss ist gerade belegt (z. B. Port noch offen, "
     "SD-Karte schon eingebunden).",
     ["ESP32 einmal neu starten (STOP bzw. Strg+D), dann das Programm wieder starten.",
      "SD-Karte nur einmal einbinden (lcdlib.sd … nicht zweimal starten)."]),

    ("zugriff", ("OSError",), [("eacces",), ("errno 13]",), ("eperm",), ("errno 1]",),
                               ("erofs",), ("errno 30]",)],
     "OSError: [Errno 13] EACCES",
     "Zugriff verweigert: die Datei/der Ordner darf so nicht geöffnet oder "
     "geändert werden.",
     ["Ist die Datei gerade noch woanders offen? Erst f.close().",
      "Ordner kann man nicht wie eine Datei öffnen; Dateinamen prüfen."]),

    ("existiert", ("OSError",), [("eexist",), ("errno 17]",)],
     "OSError: [Errno 17] EEXIST",
     "Die Datei oder der Ordner gibt es schon (z. B. os.mkdir zweimal).",
     ["Vorher prüfen, ob es den Namen gibt – oder mit try/except OSError abfangen."]),

    ("ordner", ("OSError",), [("eisdir",), ("errno 21]",), ("enotdir",), ("errno 20]",),
                              ("enotempty",), ("errno 39]",), ("errno 90]",)],
     "OSError: [Errno 21] EISDIR",
     "Ordner und Datei verwechselt (Ordner wie Datei geöffnet, Datei wie Ordner "
     "benutzt, oder Ordner zum Löschen nicht leer).",
     ["Pfad prüfen: \"/sd/daten.csv\" ist eine Datei, \"/sd\" ein Ordner.",
      "Ordner erst leeren, dann os.rmdir()."]),

    ("ungueltig", ("OSError",), [("einval",), ("errno 22]",)],
     "OSError: [Errno 22] EINVAL",
     "Ein Wert für die Hardware ist ungültig (z. B. falsche Pins für I²C/SD, "
     "falsche Einstellung beim WLAN oder Dateimodus).",
     ["Pins und Werte in der genannten Zeile mit docs/HARDWARE.md vergleichen.",
      "Dateimodus: \"r\", \"w\" oder \"a\" (bzw. \"rb\", \"wb\")."]),

    ("sd_karte", ("OSError",), [("sd card",), ("no sd",), ("card",)],
     "OSError: no SD card",
     "Die SD-Karte antwortet nicht.",
     ["Karte richtig einstecken, FAT32 formatieren, Kabel und Pins prüfen.",
      "Siehe docs/HARDWARE.md (SD-Karte)."]),

    ("wlan", ("OSError", "RuntimeError"), [("wifi",), ("wlan",)],
     "OSError: Wifi Internal Error",
     "Das WLAN des ESP32 meldet ein Problem.",
     ["ESP32 neu starten (Strg+D) und WLAN ganz am Anfang des Programms starten.",
      "WLAN-Name und Passwort prüfen; nur 2,4-GHz-WLAN geht."]),

    ("ssl", ("OSError",), [("mbedtls",), ("ssl",), ("tls",)],
     "OSError: (-29312, 'MBEDTLS_ERR_SSL_CONN_EOF')",
     "Die verschlüsselte Verbindung (https) ist abgebrochen.",
     ["WLAN prüfen und es noch einmal versuchen; Uhrzeit des ESP32 stellen "
      "(ntptime) hilft manchmal.",
      "Für lcdlib.transfer im eigenen WLAN wird kein https gebraucht."]),

    ("os_sonst", ("OSError",), [()],
     "OSError: [Errno 95] EOPNOTSUPP",
     "Ein Problem mit Hardware, Datei oder WLAN (die Nummer sagt, welches).",
     ["Kabel und Stromversorgung prüfen; ESP32 einmal neu starten.",
      "Die genaue Meldung in den KI-Support einfügen."]),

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

    ("einrueckung_syntax", ("SyntaxError",), [("indent",)],
     "SyntaxError: unindent doesn't match any outer indent level",
     "Die Einrückung (Leerzeichen am Zeilenanfang) passt zu keiner Ebene darüber.",
     ["Pro Ebene genau 4 Leerzeichen; die Zeile genauso weit einrücken wie die "
      "Zeilen derselben Ebene.",
      "Keine Tabs mit Leerzeichen mischen (Thonny: Bearbeiten → Alles auswählen, "
      "dann Tab/Umschalt+Tab)."]),

    ("zuweisung_syntax", ("SyntaxError",),
     [("can't assign to",), ("cannot assign to",), ("maybe you meant '=='",)],
     "SyntaxError: can't assign to expression",
     "Links vom = steht etwas, dem man nichts zuweisen kann – oft steht = statt == "
     "in einem if.",
     ["Vergleichen mit ==: if wert == 1:",
      "Zuweisen: der Variablenname steht LINKS: zeit = 5 (nicht 5 = zeit)."]),

    ("parameter", ("SyntaxError",),
     [("non-default argument",), ("without a default follows",),
      ("positional arg after keyword",), ("positional argument follows keyword",)],
     "SyntaxError: positional arg after keyword arg",
     "Die Reihenfolge der Werte in den Klammern stimmt nicht: Werte mit "
     "name=… müssen hinten stehen.",
     ["Aufruf: f(1, 2, seconds=3) statt f(seconds=3, 1, 2)",
      "def: def f(a, b=5): statt def f(a=5, b):"]),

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

    ("unicode", ("UnicodeError", "UnicodeDecodeError", "UnicodeEncodeError", "LookupError"),
     [()],
     "UnicodeError",
     "Ein Sonderzeichen kann nicht gelesen oder geschrieben werden.",
     ["Datei als UTF-8 speichern; Umlaute im Dateinamen vermeiden.",
      "Bytes in Text: daten.decode() (ohne Angabe = UTF-8)."]),

    ("assert", ("AssertionError",), [()],
     "AssertionError: Wert falsch",
     "Eine Prüfung mit assert ist falsch ausgegangen – das Programm hält "
     "absichtlich an.",
     ["Die Bedingung hinter assert in der genannten Zeile ansehen: welcher Wert "
      "stimmt nicht? Mit print() ausgeben."]),

    ("nicht_da", ("NotImplementedError",), [()],
     "NotImplementedError",
     "Diese Funktion gibt es auf diesem Gerät (oder in MicroPython) nicht.",
     ["In docs/HARDWARE.md nachsehen, was der ESP32 kann; anderen Befehl nehmen."]),

    ("iterator_leer", ("StopIteration", "StopAsyncIteration", "GeneratorExit"), [()],
     "StopIteration",
     "next() wurde aufgerufen, obwohl keine Werte mehr da sind.",
     ["Statt next() eine for-Schleife benutzen: for x in werte:",
      "In einem Generator (yield) nicht raise StopIteration schreiben, sondern return."]),

    ("ende", ("SystemExit",), [()],
     "SystemExit",
     "sys.exit() wurde aufgerufen – das Programm hat sich absichtlich beendet.",
     ["Kein Fehler. Soll es weiterlaufen, sys.exit() entfernen."]),

    ("eingabe_ende", ("EOFError",), [()],
     "EOFError",
     "input() wartet auf eine Eingabe, aber es kommt keine mehr (z. B. ohne "
     "Thonny am Strom oder Kommandozeile geschlossen).",
     ["Ohne PC: statt input() Taster oder lcdlib-Tastatur benutzen."]),

    ("zu_lange", ("TimeoutError", "CancelledError"), [()],
     "TimeoutError",
     "Eine Aufgabe (asyncio) hat zu lange gedauert oder wurde abgebrochen.",
     ["Zeit bei wait_for(…, timeout) größer machen oder prüfen, warum die Aufgabe hängt."]),

    ("rechenfehler", ("ArithmeticError",), [()],
     "ArithmeticError",
     "Eine Rechnung ging nicht (zu groß, durch 0 …).",
     ["Werte vor der Rechnung mit print() prüfen."]),

    ("viper", ("ViperTypeError",), [()],
     "ViperTypeError",
     "In einer @micropython.viper-Funktion passt eine Variablenart nicht.",
     ["@micropython.viper entfernen oder Variablen mit int(...) festlegen."]),

    ("typ_sonst", ("TypeError",), [()],
     "TypeError: function takes no arguments",
     "Ein Wert hat die falsche Art (Zahl, Text, Liste, None …) für diesen "
     "Befehl – oder es sind zu viele/zu wenige Werte in den Klammern.",
     ["Mit print(type(wert), wert) nachsehen, was die Werte in der Zeile sind.",
      "In docs/BEFEHLE.md nachsehen, welche Werte der Befehl braucht."]),

    ("wert_sonst", ("ValueError",), [()],
     "ValueError: invalid format",
     "Der Wert hat die richtige Art (z. B. Text oder Zahl), aber einen Inhalt, "
     "den der Befehl nicht annimmt.",
     ["Den Wert in der genannten Zeile mit print(repr(wert)) ausgeben.",
      "In docs/BEFEHLE.md nachsehen, welche Werte erlaubt sind."]),

    ("laufzeit_sonst", ("RuntimeError",), [()],
     "RuntimeError: irgendwas",
     "Beim Ausführen ist etwas schiefgegangen, das Python nicht genauer einordnet. "
     "Der Text nach dem Doppelpunkt sagt, was los ist.",
     ["Im Traceback die genannte Zeile ansehen; den Text der Meldung lesen.",
      "Hardware (WLAN, I²C, SD) beteiligt? ESP32 einmal neu starten (Strg+D)."]),

    ("eigene", ("Exception", "BaseException", "error"), [()],
     "Exception: eigene Meldung",
     "Ein Programmteil hat diesen Fehler absichtlich ausgelöst (raise). Der "
     "Text nach dem Doppelpunkt sagt, was los ist.",
     ["Im Traceback die Zeile mit raise suchen – davor steht, warum.",
      "Steht die Zeile in einer Bibliothek, liegt es meist an deinem Aufruf "
      "(Werte prüfen)."]),
]

# Unterarten (PC-Python) gehören zu diesen Fehlerarten
_ALIAS = {
    "FileNotFoundError": "OSError", "FileExistsError": "OSError", "PermissionError": "OSError",
    "IsADirectoryError": "OSError", "NotADirectoryError": "OSError", "TimeoutError": "OSError",
    "ConnectionError": "OSError", "ConnectionRefusedError": "OSError",
    "ConnectionResetError": "OSError", "ConnectionAbortedError": "OSError",
    "BrokenPipeError": "OSError", "BlockingIOError": "OSError", "InterruptedError": "OSError",
    "ProcessLookupError": "OSError", "ChildProcessError": "OSError",
    "ModuleNotFoundError": "ImportError", "UnboundLocalError": "NameError",
    "RecursionError": "RuntimeError", "TabError": "IndentationError",
    "FloatingPointError": "ArithmeticError", "UnicodeTranslateError": "UnicodeError",
}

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


def _os_text(low):
    """OSError(116) zeigt nur „116“ (oder „(116, 'ETIMEDOUT')“) – wie [errno 116]."""
    t = low.strip().strip("()").split(",")[0].strip()
    if t[:1] == "-":
        t2 = t[1:]
    else:
        t2 = t
    if t2.isdigit():
        return "[errno {}] ".format(t) + low
    return low


def find_rule(kind, msg):
    """Passende Regel zu Fehlerart und Meldung (oder None)."""
    low = msg.lower()
    kinds = [kind]
    if kind in _ALIAS:
        kinds.append(_ALIAS[kind])
    if "OSError" in kinds:
        low = _os_text(low)
    for k in kinds:
        for rule in RULES:
            if _matches(rule, k, low):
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


_BASIS = ("OSError", "ValueError", "TypeError", "IndexError", "KeyError", "LookupError",
          "AttributeError", "NameError", "ImportError", "RuntimeError", "ArithmeticError",
          "MemoryError", "AssertionError", "StopIteration", "Exception")


def _basis(e):
    """Eingebaute Fehlerart, von der eine eigene Fehlerklasse abstammt."""
    import builtins
    for k in _BASIS:
        t = getattr(builtins, k, None)
        if t is not None and isinstance(e, t):
            return k
    return "Exception"


def explain(e, names=None, tb=None):
    """Kompletten Hilfetext zu einer Ausnahme e zurückgeben."""
    kind = type(e).__name__
    if kind != "LCDError" and find_rule(kind, str(e)) is None:
        kind = _basis(e)                # eigene Fehlerklasse: wie ihre Grundart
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
    name = type(e).__name__
    out.append("Was:  {}: {}".format(name, msg) if msg else "Was:  " + name)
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


def _main_names():
    """Namen aus dem eigenen Programm (für „Meintest du …?“)."""
    m = sys.modules.get("__main__")
    try:
        return [n for n in dir(m) if not n.startswith("__")] if m is not None else []
    except Exception:
        return []


def _merken(e):
    st = sys.modules.get("lcdlib.state")
    if st is not None:
        st.letzter = e
        st.erklaert = e


def crash(e, names=None):
    """Nach einem Absturz: Ton aus, Traceback + Erklärung ausgeben, LCD-Hinweis."""
    _stop_sound()
    _merken(e)
    text = _traceback_text(e)
    print(text.rstrip())
    try:
        print(explain(e, names if names is not None else _main_names(), text))
    except MemoryError:
        print("Zu wenig RAM für die Fehler-Hilfe. Siehe docs/FEHLER.md.")
    _show_on_lcd(e, text)


def auto(e):
    """Automatisch (aus Menüs/Tasten): nur die Erklärung – Thonny zeigt die
    Original-Meldung danach selbst."""
    _stop_sound()
    _merken(e)
    try:
        print(explain(e, _main_names()))
        print("(Darunter folgt die Original-Meldung von Python.)")
    except MemoryError:
        print("Zu wenig RAM für die Fehler-Hilfe. Siehe docs/FEHLER.md.")


def _letzte_meldung(text):
    """(Fehlerart, Meldung) aus einem eingefügten Text, z. B. dem Traceback."""
    for line in reversed(text.strip().split("\n")):
        line = line.strip()
        if not line or line.startswith("File ") or line.startswith("Traceback"):
            continue
        kind, sep, msg = line.partition(":")
        kind = kind.strip().split(".")[-1]
        if kind and (kind[0].isupper() or kind == "error") and \
                all(c.isalpha() or c.isdigit() or c == "_" for c in kind):
            return kind, msg.strip() if sep else ""
        return "", line
    return "", ""


def explain_str(text, names=None):
    """Erklärung zu einer eingefügten Fehlermeldung (Text)."""
    kind, msg = _letzte_meldung(text)
    if kind == "LCDError" and msg.startswith("LCD ERROR: "):
        msg = msg[11:]
    out = [LINE, "FEHLER-HILFE (lcdlib)"]
    pos = where(text)
    if pos:
        f, num, func, lib = pos
        s = "Wo:   Zeile {}".format(num)
        if func and func != "<module>":
            s += ", in {}".format(func)
        out.append(s)
    if not kind:
        out.append("Ich finde keine Fehlermeldung im Text. Die LETZTE Zeile der")
        out.append("roten Meldung einfügen, z. B.:")
        out.append("  lcdlib.erklaere(\"NameError: name 'zeit' isn't defined\")")
        out.append(LINE)
        return "\n".join(out)
    out.append("Was:  {}: {}".format(kind, msg) if msg else "Was:  " + kind)
    out += explain_text(kind, msg, names)
    out.append("Mehr Hilfe: docs/FEHLER.md oder KI-Support (Meldung einfügen).")
    out.append(LINE)
    return "\n".join(out)


def erklaere(fehler=None, names=None):
    """Fehler erklären und ausgeben: Ausnahme (aus try/except) oder Text
    (die eingefügte rote Meldung). Ohne Wert: der letzte Fehler."""
    if names is None:
        names = _main_names()
    if fehler is None:
        st = sys.modules.get("lcdlib.state")
        fehler = getattr(st, "letzter", None) if st is not None else None
        if fehler is None:
            print("Noch kein Fehler gespeichert. Die rote Meldung einfügen:")
            print("  lcdlib.erklaere(\"NameError: name 'zeit' isn't defined\")")
            print("Tipp: Programm mit lcdlib.run(Start, globals()) starten – dann")
            print("wird jeder Absturz automatisch erklärt.")
            return None
    if isinstance(fehler, BaseException):
        print(explain(fehler, names))
    else:
        print(explain_str(str(fehler), names))
    return None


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
