# Fehlermeldungen und Lösungen

> Diese Datei wird erzeugt: `python tools/fehler_doku.py` – nicht von Hand ändern.

**Tipp:** Ganz unten im Programm `lcdlib.run(An, globals())` statt `An()`
schreiben. Dann steht bei einem Absturz in der Kommandozeile automatisch,
in welcher Zeile der Fehler ist und was du ändern musst.

So liest du eine Fehlermeldung in Thonny:

```
Traceback (most recent call last):
  File "<stdin>", line 258, in Trainieren    ← von hier aufgerufen
  File "<stdin>", line 107, in Reax_Test     ← HIER ist der Fehler (letzte Zeile)
TypeError: function takes 1 positional arguments but 0 were given   ← was los ist
```

Die **letzte** `File …, line …`-Zeile ist die Stelle, die **unterste** Zeile
sagt, welcher Fehler es ist. Unten diesen Fehler suchen (Strg+F).

## Fehler von Python (Absturz mit Traceback)

### LCDError: LCD ERROR: Adresse 0x27 nicht gefunden.

**Bedeutet:** Die Bibliothek meldet ein Problem – der Text der Meldung sagt, was los ist.

**So behebst du es:**

- Den Text nach „LCD ERROR:“ lesen, dort steht die Lösung.
- Geht es um das LCD: USB ziehen, SDA → GPIO 21, SCL → GPIO 22, GND, VCC prüfen.
- Adresse unbekannt? lcdlib.scan_i2c() in der Kommandozeile eingeben.

### NameError: local variable referenced before assignment

Auch so: `UnboundLocalError: cannot access local variable 'x' where it is not associated with a value`  
Auch so: `UnboundLocalError: local variable 'x' referenced before assignment`  

**Bedeutet:** Die Funktion gibt einer Variablen einen neuen Wert (x = …), liest sie aber schon vorher. Darum hält Python sie für eine lokale Variable.

**So behebst du es:**

- Ganz oben in die Funktion (direkt unter def) schreiben: global …
- Bei mehreren Variablen: global A, B, C
- In MicroPython steht der Name nicht in der Meldung – in der genannten Zeile nachsehen, welche Variable gelesen wird.

### NameError: name 'Zeit' isn't defined

Auch so: `NameError: name 'Zeit' is not defined`  

**Bedeutet:** Python kennt den Namen „Zeit“ nicht.

**So behebst du es:**

- Tippfehler? Groß-/Kleinschreibung zählt (Zeit ≠ zeit).
- Variable oder Funktion erst WEITER UNTEN angelegt? Dann muss sie vor dem Aufruf stehen (def … oben, Aufruf ganz unten).
- Variable nur in einer anderen Funktion angelegt? Als Wert übergeben (f(Zeit) / def f(Zeit):) oder dort global Zeit schreiben.
- Kommt der Name aus einer Bibliothek? Dann fehlt oben der import.

### TypeError: function takes 1 positional arguments but 0 were given

Auch so: `TypeError: function missing 1 required positional arguments`  
Auch so: `TypeError: f() missing 1 required positional argument: 'zeit'`  
Auch so: `TypeError: f() takes 0 positional arguments but 1 was given`  

**Bedeutet:** Beim Aufruf einer Funktion stimmt die Anzahl der Werte in den Klammern nicht.
Sie braucht 1, bekommen hat sie 0.

**So behebst du es:**

- In der genannten Zeile den Aufruf suchen und so viele Werte in die Klammern schreiben, wie bei def … in den Klammern stehen.
- Oft steht noch ein alter Aufruf ohne Werte im Programm: mit Strg+F nach dem Funktionsnamen suchen.
- Funktionen für Menüs (menu.add("Text", Funktion)) dürfen keine Werte brauchen – def Funktion(): mit leeren Klammern.

### TypeError: unexpected keyword argument 'secnds'

Auch so: `TypeError: f() got an unexpected keyword argument 'secnds'`  

**Bedeutet:** Ein Name vor einem = in den Klammern ist falsch geschrieben oder gibt es bei diesem Befehl nicht: „secnds“.

**So behebst du es:**

- Schreibweise prüfen, z. B. seconds= statt secnds=.
- In docs/BEFEHLE.md nachsehen, welche Namen der Befehl kennt.

### TypeError: function doesn't take keyword arguments

**Bedeutet:** Dieser Befehl will die Werte ohne Namen (ohne name=).

**So behebst du es:**

- Die Werte nur in der richtigen Reihenfolge schreiben: f(5) statt f(wert=5).

### TypeError: unsupported types for __add__: 'int', 'NoneType'

Auch so: `TypeError: unsupported types for __lt__: 'NoneType', 'int'`  
Auch so: `TypeError: can't convert NoneType to int`  
Auch so: `TypeError: '>' not supported between instances of 'NoneType' and 'int'`  
Auch so: `TypeError: unsupported operand type(s) for +: 'int' and 'NoneType'`  

**Bedeutet:** Eine Variable ist None (= „kein Wert“), damit kann man nicht rechnen oder vergleichen.

**So behebst du es:**

- menu.run() gibt bei „Zurück“ None zurück – danach prüfen: if wert is None: return
- Eine Funktion ohne return liefert None – return wert ergänzen.
- laden("Name") ohne gespeicherten Wert? Standardwert angeben: laden("Name", 0)

### TypeError: can't convert 'int' object to str implicitly

Auch so: `TypeError: unsupported types for __add__: 'str', 'int'`  
Auch so: `TypeError: can only concatenate str (not "int") to str`  

**Bedeutet:** Text und Zahl werden mit + zusammengefügt – das geht nicht direkt.

**So behebst du es:**

- Zahl in Text umwandeln: "Zeit: " + str(zeit)
- Oder einfacher mit f-String: f"Zeit: {zeit} ms"
- Soll gerechnet werden, den Text in eine Zahl umwandeln: int(text)

### TypeError: unsupported types for __lt__: 'str', 'int'

Auch so: `TypeError: '<' not supported between instances of 'str' and 'int'`  

**Bedeutet:** Zwei Werte passen für diese Rechnung oder diesen Vergleich nicht zusammen (z. B. Text und Zahl).

**So behebst du es:**

- Mit print(type(a), type(b)) nachsehen, was die Variablen enthalten.
- Text in Zahl umwandeln: int(text) – Zahl in Text: str(zahl).

### TypeError: 'int' object isn't callable

Auch so: `TypeError: 'NoneType' object isn't callable`  
Auch so: `TypeError: 'int' object is not callable`  

**Bedeutet:** Hinter etwas, das keine Funktion ist, stehen Klammern ().

**So behebst du es:**

- Heißt eine Variable genauso wie eine Funktion (z. B. Zeit = 5 und Zeit())? Dann eins umbenennen.
- Bei menu.add("Text", Funktion) die Funktion OHNE Klammern übergeben.
- Rechnen: 2*(3+4) statt 2(3+4).

### TypeError: 'NoneType' object isn't subscriptable

Auch so: `TypeError: 'NoneType' object is not subscriptable`  

**Bedeutet:** Eckige Klammern [ ] bei etwas, das keine Liste/kein Text/kein Dict ist.

**So behebst du es:**

- Ist es None? Dann hat eine Funktion nichts zurückgegeben (return fehlt).
- Mit print(variable) nachsehen, was drin steht.

### TypeError: 'int' object isn't iterable

Auch so: `TypeError: 'int' object is not iterable`  

**Bedeutet:** for … in … braucht eine Liste oder range(), keine einzelne Zahl.

**So behebst du es:**

- Statt for i in 5: schreiben: for i in range(5):

### TypeError: object of type 'int' has no len()

**Bedeutet:** len() geht nur bei Text und Listen, nicht bei Zahlen.

**So behebst du es:**

- Länge einer Zahl als Text: len(str(zahl))

### TypeError: 'str' object doesn't support item assignment

Auch so: `TypeError: 'str' object does not support item assignment`  

**Bedeutet:** Einzelne Zeichen eines Textes (oder Einträge eines Tupels) kann man nicht ändern.

**So behebst du es:**

- Einen neuen Text bauen: text = text[:3] + "X" + text[4:]
- Für änderbare Werte eine Liste [ ] statt eines Tupels ( ) benutzen.

### AttributeError: 'module' object has no attribute 'crdits'

Auch so: `AttributeError: module 'lcdlib' has no attribute 'crdits'`  

**Bedeutet:** Den Befehl „crdits“ gibt es in der Bibliothek nicht.

**So behebst du es:**

- Schreibweise prüfen (siehe docs/BEFEHLE.md).
- Neuer Befehl? Dann ist auf dem ESP32 noch die alte lcdlib – den Ordner lcdlib neu hochladen.
- Meintest du: credits ?

### AttributeError: 'NoneType' object has no attribute 'value'

**Bedeutet:** Vor dem Punkt steht etwas, das None ist (kein Wert).

**So behebst du es:**

- Wurde die Variable wirklich angelegt (z. B. RK = Pin(14, Pin.IN))?
- Gibt die Funktion davor mit return etwas zurück?

### AttributeError: 'Pin' object has no attribute 'valeu'

**Bedeutet:** Hinter dem Punkt steht ein Befehl, den dieses Ding nicht kennt: „valeu“.

**So behebst du es:**

- Schreibweise prüfen, z. B. RK.value() statt RK.valeu().
- Mit print(type(variable)) nachsehen, was die Variable ist.

### ImportError: no module named 'machine'

Auch so: `ModuleNotFoundError: No module named 'machine'`  

**Bedeutet:** Das Programm läuft am PC statt auf dem ESP32.

**So behebst du es:**

- In Thonny unten rechts „MicroPython (ESP32)“ auswählen, dann STOP und ▶.

### ImportError: no module named 'lcdlib'

Auch so: `ImportError: no module named 'lcdlib.sound'`  
Auch so: `ModuleNotFoundError: No module named 'lcdlib'`  

**Bedeutet:** Die Bibliothek (oder ein Teil davon) ist nicht auf dem ESP32.

**So behebst du es:**

- In Thonny links den Ordner lcdlib anklicken → Rechtsklick → „Hochladen nach /“ (ganzer Ordner, auch Unterordner).
- Unten bei „MicroPython device“ muss danach der Ordner lcdlib stehen.

### ImportError: can't import name 'credits'

Auch so: `ImportError: cannot import name 'credits' from 'lcdlib'`  

**Bedeutet:** „t import name “ gibt es in diesem Modul nicht.

**So behebst du es:**

- Schreibweise prüfen.
- Neuer Befehl? Dann ist auf dem ESP32 noch die alte lcdlib – neu hochladen.

### ImportError: no module named 'requests'

**Bedeutet:** Das Modul „requests“ gibt es auf dem ESP32 nicht.

**So behebst du es:**

- Schreibweise prüfen. Viele PC-Module (z. B. requests) gibt es in MicroPython nicht oder unter anderem Namen.

### ValueError: invalid syntax for integer with base 10

Auch so: `ValueError: invalid literal for int() with base 10: 'abc'`  

**Bedeutet:** int() oder float() bekommt einen Text, der keine Zahl ist (z. B. "" oder "12a").

**So behebst du es:**

- Vorher prüfen: if text.isdigit(): zahl = int(text)
- Mit print(repr(text)) nachsehen, was genau im Text steht.

### ValueError: invalid pin

**Bedeutet:** Diese GPIO-Nummer gibt es nicht oder sie ist nicht erlaubt.

**So behebst du es:**

- ESP32: GPIO 0–39 benutzen, NICHT 6–11 (Flash).
- GPIO 34–39 können nur lesen (keine LED, kein Ton, kein Pull-up).

### ValueError: too many values to unpack

**Bedeutet:** Links vom = stehen mehr oder weniger Variablen, als rechts Werte kommen.

**So behebst du es:**

- Anzahl angleichen, z. B. a, b = 1, 2

### ValueError: math domain error

**Bedeutet:** Eine Rechnung ist mathematisch nicht erlaubt (z. B. Wurzel aus einer negativen Zahl).

**So behebst du es:**

- Werte vor der Rechnung mit print() prüfen.

### ZeroDivisionError: divide by zero

Auch so: `ZeroDivisionError: integer division or modulo by zero`  
Auch so: `ZeroDivisionError: division by zero`  

**Bedeutet:** Es wird durch 0 geteilt (z. B. Summe // Versuche mit Versuche = 0).

**So behebst du es:**

- Vorher prüfen: if Versuche == 0: ergebnis = 0  else: ergebnis = summe // Versuche

### IndexError: list index out of range

**Bedeutet:** Die Liste (oder der Text) hat weniger Einträge als die Nummer in [ ].

**So behebst du es:**

- Zählen beginnt bei 0: das erste Element ist liste[0], das letzte liste[-1].
- Vorher prüfen: if i < len(liste):

### KeyError: 'Signal'

**Bedeutet:** Im Dictionary (z. B. aus einer JSON-Datei) gibt es den Eintrag Signal nicht.

**So behebst du es:**

- Mit Standardwert lesen: daten.get("Signal", 1)
- Schreibweise des Namens prüfen.
- Steht der Name in geschweiften Klammern in einem Text mit .format()? Dann .format(name=wert) schreiben – oder bei einem OLED-Emoji die Klammern doppelt schreiben (siehe docs/OLED.md).

### OSError: [Errno 2] ENOENT

Auch so: `OSError: [Errno 2] No such file or directory`  

**Bedeutet:** Die Datei oder der Ordner existiert nicht.

**So behebst du es:**

- Dateiname und Ordner prüfen (Groß-/Kleinschreibung).
- Beim ersten Start gibt es die Datei noch nicht: mit try/except OSError abfangen (siehe speichern/laden).

### OSError: [Errno 19] ENODEV

**Bedeutet:** Ein I²C-Gerät (LCD, Uhr) antwortet nicht.

**So behebst du es:**

- Kabel prüfen: SDA → GPIO 21, SCL → GPIO 22, GND, VCC (Wackelkontakt?).
- lcdlib.scan_i2c() zeigt, welche Geräte gefunden werden.

### OSError: [Errno 116] ETIMEDOUT

Auch so: `OSError: [Errno 110] ETIMEDOUT`  

**Bedeutet:** Zeitüberschreitung: ein Gerät (I²C) oder der PC (WLAN) antwortet nicht.

**So behebst du es:**

- I²C: Kabel prüfen, Kabel kürzer machen, lcdlib.init(..., i2c_retries=5).
- WLAN: Ist der PC-Empfänger gestartet? Stimmt die IP-Adresse?

### OSError: [Errno 5] EIO

**Bedeutet:** Übertragungsfehler auf dem I²C-Bus (meist Wackelkontakt).

**So behebst du es:**

- Kabel fest stecken, Steckbrett-Kontakte prüfen.
- lcdlib.init(..., i2c_retries=5) versucht es mehrmals.

### OSError: [Errno 28] ENOSPC

**Bedeutet:** Der Speicher (Flash oder SD-Karte) ist voll.

**So behebst du es:**

- Alte Dateien löschen (Thonny: Rechtsklick → Löschen).

### OSError: WiFi Out of Memory

Auch so: `OSError: [Errno 12] ENOMEM`  

**Bedeutet:** Zu wenig RAM (oft beim Starten von WLAN).

**So behebst du es:**

- WLAN ganz am Anfang des Programms starten (bevor viel geladen ist).
- Nicht benutzte imports entfernen, vorher import gc und gc.collect().

### OSError: [Errno 113] EHOSTUNREACH

Auch so: `OSError: [Errno 104] ECONNRESET`  
Auch so: `OSError: [Errno 111] ECONNREFUSED`  

**Bedeutet:** Die Verbindung zum PC (WLAN) klappt nicht.

**So behebst du es:**

- Ist der Empfänger am PC gestartet? Gleiche IP-Adresse und gleicher Port?
- Sind ESP32 und PC im selben WLAN? Firewall am PC erlauben.

### MemoryError: memory allocation failed, allocating 472 bytes

**Bedeutet:** Der Arbeitsspeicher (RAM) des ESP32 ist voll.

**So behebst du es:**

- Nicht benutzte imports entfernen (z. B. WLAN, SD-Karte).
- Ganz oben: import gc und gc.collect() – mit print(gc.mem_free()) messen.
- Große Listen kleiner machen oder in Dateien speichern.

### RuntimeError: maximum recursion depth exceeded

Auch so: `RecursionError: maximum recursion depth exceeded`  
Auch so: `***ERROR*** A stack overflow in task mp_task has been detected.`  

**Bedeutet:** Eine Funktion ruft sich immer wieder selbst (oder Hauptmenü()) auf, bis der Speicher voll ist.

**So behebst du es:**

- Zurück zum Menü mit return – NICHT Hauptmenü() aufrufen.
- Wiederholen mit while True: … statt die eigene Funktion erneut aufzurufen.
- Im Traceback steht dieselbe Funktion oft viele Male hintereinander – dort suchen.

### KeyboardInterrupt

**Bedeutet:** Das Programm wurde mit STOP (oder Strg+C) beendet – das ist kein Fehler.

**So behebst du es:**

- Nichts zu tun. Zum Neustarten ▶ drücken.

### IndentationError: unexpected indent

Auch so: `IndentationError: unindent doesn't match any outer indent level`  
Auch so: `IndentationError: expected an indented block`  

**Bedeutet:** Die Einrückung (Leerzeichen am Zeilenanfang) stimmt nicht.

**So behebst du es:**

- Pro Ebene genau 4 Leerzeichen; alles unter def/if/while/for eine Ebene tiefer.
- Keine Tabs mit Leerzeichen mischen.
- In Thonny: Zeilen markieren, Tab = weiter rein, Umschalt+Tab = raus.

### SyntaxError: 'break'/'continue' outside loop

Auch so: `SyntaxError: 'continue' not properly in loop`  

**Bedeutet:** break oder continue steht nicht in einer while- oder for-Schleife.

**So behebst du es:**

- Fehlt die Zeile while True: darüber?
- Sind die Zeilen darunter weiter eingerückt als while?
- Aus einer Funktion geht man mit return, nicht mit break.

### SyntaxError: 'return' outside function

**Bedeutet:** return steht nicht in einer Funktion (nicht eingerückt unter def).

**So behebst du es:**

- Einrückung prüfen: return muss unter def … eingerückt sein.

### SyntaxError: identifier redefined as global

**Bedeutet:** global steht zu spät in der Funktion.

**So behebst du es:**

- global … muss die ERSTE Zeile direkt unter def sein.

### SyntaxError: invalid syntax

Auch so: `SyntaxError: can't assign to expression`  

**Bedeutet:** Python versteht die Zeile nicht – meist ein kleiner Tippfehler. Oft ist der Fehler in der Zeile DAVOR.

**So behebst du es:**

- Doppelpunkt am Ende von if/elif/else/def/while/for vergessen?
- Klammer ( oder Anführungszeichen " nicht geschlossen (auch eine Zeile davor)?
- Im if == statt = schreiben; and/or statt &&/||.
- Doppelt eingefügter Code (z. B. zwei def-Zeilen übereinander)?

### OverflowError: overflow converting long int to machine word

**Bedeutet:** Eine Zahl ist zu groß für diesen Befehl.

**So behebst du es:**

- Kleinere Zahl benutzen (z. B. als „sehr groß“-Startwert 999999).

### UnicodeError

**Bedeutet:** Ein Sonderzeichen kann nicht gelesen oder geschrieben werden.

**So behebst du es:**

- Datei als UTF-8 speichern; Umlaute im Dateinamen vermeiden.

## Meldungen der Bibliothek (LCD ERROR / TON-FEHLER / OLED-FEHLER)

Diese Meldungen schreibt lcdlib selbst in die Kommandozeile – das
Programm läuft dabei meist weiter. Die Lösung steht schon im Text
(„…“ steht für Werte wie Pins, Namen oder Zahlen).

### LCD und I²C

- **add_lcd(): sda und scl beide angeben (oder beide weglassen).**

- **Adresse … nicht gefunden.**
  Gefunden: …
  Tipp: lcdlib.scan_i2c()

- **Adresse … nicht gefunden.**
  Keine I2C-Geräte am Bus (SDA=…, SCL=…). Verkabelung prüfen.

- **Adresse … wird schon von einem LCD benutzt.**
  Zwei LCDs am selben Bus brauchen verschiedene Adressen
  (Lötbrücken A0-A2 am Adapter).

- **Ein eigenes Zeichen braucht genau 8 Zeilen (nicht …).**

- **Fehlermodus muss "print" oder "raise" sein.**

- **I2C konnte nicht gestartet werden (SDA=…, SCL=…): …**
  Pins prüfen – Standard: sda=21, scl=22.

- **Kein LCD gefunden. Gefundene Geräte: …**
  Verkabelung (SDA/SCL/VCC/GND) prüfen.

- **Kein weiteres LCD gefunden (SDA=…, SCL=…).**
  Schon benutzt: …
  Tipp: lcdlib.scan_i2c()

- **Keine Antwort vom LCD an Adresse 0x….**
  Verkabelung (SDA/SCL/VCC/GND) prüfen.

- **LCD ist noch nicht gestartet.**
  Zuerst lcdlib.init(...) aufrufen.

- **Modul 'machine' fehlt. Läuft das Programm auf dem ESP32?**

- **overflow muss "cut", "wrap" oder "error" sein.**

- **pin_map muss jedem Signal ein anderes Bit 0..7 zuordnen.**

- **Position muss aus ganzen Zahlen bestehen (x=…, y=…).**
  Beispiel: lcdlib.print_at(0, 1, "Text")

- **Position X=… liegt außerhalb des Displays (0..…).**

- **Position Y=… liegt außerhalb des Displays (0..…).**

- **print_number erwartet eine Zahl, nicht '…'.**
  Text mit print_at(...) ausgeben.

- **ROM muss 'A00' oder 'A02' sein.**

- **Speicherplatz … ungültig. Erlaubt sind 0..7.**

- **Text '…' ist zu lang (… Zeichen, Platz: …).**
  Kürzer schreiben oder lcdlib.print_wrap(...) benutzen.

- **Text hat mehr Zeilen, als das Display hat (…).**
  Weniger \n benutzen oder auf mehrere Seiten verteilen.

- **text_direction muss LEFT_TO_RIGHT oder RIGHT_TO_LEFT sein.**

- **Unbekannte Einstellung '…'.**
  Erlaubt: …

- **Unbekannte pin_map '…'. Erlaubt: … oder ein dict.**

- **Unbekannter Zeichensatz '…'. Erlaubt: …**

- **Unbekanntes Zeichen '…'.**
  lcdlib.glyph_names() zeigt alle eingebauten.

- **Ungültige Displaygröße …x….**
  Unterstützt: 16x2 und 20x4 (außerdem 16x4, 20x2, 8x2, 16x1, 40x2).

- **Ungültige I2C-Adresse ….**
  Meist 0x27 oder 0x3F – lcdlib.scan_i2c() zeigt sie.

- **use(): Dieses LCD ist nicht angemeldet.**
  Erst lcd2 = lcdlib.add_lcd(...), dann lcdlib.use(lcd2).

- **use(…): Es gibt nur … LCD(s).**
  Nummer 1 bis … angeben.

- **Zeichencode … ungültig (0..255).**

### Tasten

- **GPIO … ist doppelt belegt (… und …).**
  Jede Taste braucht einen eigenen Pin.

- **Taste '…' ist nicht definiert. Erst lcdlib.buttons(...) aufrufen.**

### Menüs, Tastaturen, Seiten

- **'…' ist keine Option von '…'.**
  Möglich: …

- **add_list: options darf nicht leer sein.**
  Beispiel: menu.add_list("Modus", ["AN", "AUS"])

- **add_range: min_value ist größer als max_value.**
  Beispiel: menu.add_range("Zahl", 5, min_value=0, max_value=10)

- **Keine Startseite. lcdlib.start(menu) oder set_home_page(...).**

- **Menümodus muss "scroll" oder "page" sein.**

- **Menüpunkt '…' hat keinen Wert.**
  Nur add_toggle/add_list/add_range haben Werte. Name richtig geschrieben?

- **Tastatur-Layout enthält keine Tasten.**

- **Tastatur-Layout fehlerhaft: …**

- **Tastatur-Layout ist breiter als das LCD (… Spalten).**
  Zeile: …

- **Tastaturen brauchen ein LCD mit mindestens 2 Zeilen.**

### Meldungen und UI-Elemente

- **message(): seconds muss eine Zahl sein, nicht ….**
  Titel so angeben: message(text, title=...)

### Listen

- **Liste '…': Speichern fehlgeschlagen (…).**
  Speicher voll?

- **Liste(): Bitte einen Namen angeben, z. B. Liste("Zeiten").**

### Ton (TON-FEHLER)

- **Lautstärke muss eine Zahl von 0 bis 10 sein, nicht ….**

- **Melodie fehlerhaft bei '…'.**
  Beispiel: sound.play("C4 E4 G4 C5:2")

- **Ton ist noch nicht gestartet.**
  Zuerst sound.init(pin=...) aufrufen.

- **Ton konnte nicht gestartet werden (…).**
  Pins … prüfen.

- **Ton: entweder pin=... (einfacher Lautsprecher) ODER**
  bclk=..., lrc=..., din=... (I2S-Verstärker) angeben, nicht beides.

- **Ton: Für den I2S-Verstärker alle drei Pins angeben:**
  sound.init(bclk=14, lrc=13, din=4)

- **Ton: Jeder Pin darf nur einmal vorkommen: …**

- **Ton: Pin fehlt. Beispiele:**
  sound.init(pin=4)                    einfacher Lautsprecher/Piezo
  sound.init(bclk=14, lrc=13, din=4)   I2S-Verstärker MAX98357A

- **tone(): hz und ms dürfen nicht negativ sein.**

- **tone(): hz und ms müssen Zahlen sein, z. B. tone(440, 500).**

- **Unbekannter Ton '…'. Vorhanden: …**

- **WAV-Datei '…' geht nicht: ….**
  Tipp: als WAV, 16 Bit, mono speichern.

- **WAV-Datei '…' nicht gefunden.**
  Auf der SD-Karte: "/sd/…"

- **WAV-Datei '…': …**

- **WAV-Dateien brauchen einen I2S-Verstärker (z. B. MAX98357A):**
  sound.init(bclk=14, lrc=13, din=4)

- **WAV-Format wird nicht unterstützt (… Hz): …**
  Tipp: als WAV, 16 Bit, mono, 8000–44100 Hz speichern.

### OLED (OLED-FEHLER)

- **align muss "left", "center" oder "right" sein.**

- **count muss 1 oder 2 sein (nicht …).**

- **display=… gibt es nicht. …**

- **Für das zweite OLED sda2 UND scl2 angeben.**

- **height muss 64 oder 32 sein (nicht …).**

- **Kein OLED an Adresse ….**
  Gefunden: …

- **Kein OLED gefunden (erwartet 0x3C oder 0x3D).**
  Gefunden: …
  VCC an 3.3V, GND, SDA, SCL prüfen (Standard: SDA=21, SCL=22).

- **Nur ein OLED gefunden (…), count=2 verlangt zwei.**
  Zwei OLEDs am selben Bus brauchen verschiedene Adressen
  (0x3C und 0x3D: Widerstand auf der Rückseite umlöten)
  oder das zweite an eigene Pins: oled.init(sda2=.., scl2=..).

- **OLED-Typ '…' unbekannt. Möglich: SSD1306, SH1106.**

- **richtung="…" gibt es nicht. Möglich: "links", "rechts", "hoch", "runter".**

- **size muss 1 bis 8 sein (1 = klein, 2 = doppelt so groß ...).**

- **size muss zwischen 8 und 128 liegen (z. B. 16, 32, 48, 64).**

- **size=… ist zu groß für ein … Punkte hohes OLED.**

- **size=… ist zu groß: das OLED ist nur … Punkte hoch.**

- **Zeile … gibt es nicht. Bei size=… gehen die Zeilen 0 bis ….**

- **Zweites OLED an Adresse … nicht gefunden.**
  Gefunden: …

- **Zweites OLED nicht gefunden (Pins SDA=…, SCL=…).**
  Gefunden: …

- **… (Adresse 0x…) antwortet nicht (…).**
  Kabel SDA/SCL, VCC und GND prüfen.

- **… muss eine Zahl sein, z. B. ….**

- **… muss zwischen … und … liegen (bekommen: …).**

### Uhrzeitmodul

- **Kein Uhrzeitmodul gefunden (erwartet 0x68 oder 0x51).**
  Gefunden: …
  VCC, GND, SDA, SCL prüfen.

- **rtc.set(): nur Zahlen, z. B. rtc.set(2026, 12, 3, 14, 30).**

- **rtc.…(): … als Zahl angeben, z. B. rtc.…(…).**

- **rtc.…(…): … muss 0 bis … sein.**

- **Temperatur gibt es nur beim DS3231 (dieses Modul: …).**

- **Uhrzeit ungültig: ….**
  Beispiel: rtc.set(2026, 12, 3, 14, 30)

- **Uhrzeitmodul '…' unbekannt. Möglich: DS3231, DS1307, PCF8563.**

- **Uhrzeitmodul antwortet nicht (…).**
  Kabel prüfen.

- **Uhrzeitmodul antwortet nicht richtig (…).**
  Kabel SDA/SCL prüfen.

- **Uhrzeitmodul … nicht gefunden (Adresse …).**
  Gefunden: …

- **Uhrzeitmodul: Stellen fehlgeschlagen (…).**
  Kabel SDA/SCL prüfen.

- **Uhrzeitmodul: …**

- **Zeit aus dem Internet holen ging nicht (…).**
  WLAN verbunden? transfer.connect(...)

### SD-Karte

- **'…' existiert schon.**

- **'…' nicht gefunden.**

- **Datei '…' ist zu groß für den RAM.**
  sd.read_lines() oder sd.read(name, size=...) verwenden.

- **Datei '…' nicht gefunden.**

- **Formatieren nur mit echter SD-Karte möglich.**

- **Keine SD-Karte gefunden.**
  Pins prüfen (CS=…, SCK=…, MOSI=…, MISO=…).
  …

- **Ordner '…' konnte nicht gelöscht werden (nicht leer?).**

- **SD-Karte konnte nicht eingehängt werden (…).**
  Ist sie FAT32-formatiert?

- **SD-Karte nicht gestartet. Zuerst sd.init() aufrufen.**

- **… '…' fehlgeschlagen: ….**
  SD-Karte richtig eingesteckt? Name richtig?
