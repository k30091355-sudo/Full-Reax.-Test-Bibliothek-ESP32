# Anleitung: Menü und Tastaturen selbst programmieren

In dieser Anleitung schreibst du **von einer leeren Datei aus** ein eigenes
Programm mit

- einem **Auswahlmenü** mit Untermenü,
- der **Buchstabentastatur** (Name eingeben),
- der **Zahlentastatur** (Alter eingeben).

Jeder Schritt zeigt das **ganze Programm** – du kannst es jedes Mal komplett
kopieren. Darunter siehst du, was das LCD anzeigt. Diese Bilder sind nicht
gemalt: Der Code lief wirklich im LCD-Emulator.

**Voraussetzung:** Schritte 1–13 der [Thonny-Anleitung](ANLEITUNG.md) sind
erledigt – `lcdlib` ist auf dem ESP32, LCD und Tasten sind angeschlossen und
du kennst die LCD-Adresse.

**Bedienung im Programm:** ↑ ↓ wählen · **OK** oder → öffnen · ← zurück.
Eine Taste zählt, wenn du sie **loslässt**.

## Inhalt

1. [Leere Datei anlegen](#schritt-1-leere-datei-anlegen)
2. [Grundgerüst](#schritt-2-grundgerüst)
3. [Das erste Menü](#schritt-3-das-erste-menü)
4. [Menüpunkte, die etwas tun](#schritt-4-menüpunkte-die-etwas-tun)
5. [Untermenü mit Einstellungen](#schritt-5-untermenü-mit-einstellungen)
6. [Buchstabentastatur: Name eingeben](#schritt-6-buchstabentastatur-name-eingeben)
7. [Zahlentastatur: Alter eingeben](#schritt-7-zahlentastatur-alter-eingeben)
8. [Eingaben benutzen – das fertige Programm](#schritt-8-eingaben-benutzen--das-fertige-programm)
9. [Weitere Eingaben (Passwort, PIN, Kommazahl, Ja/Nein, Liste)](#schritt-9-weitere-eingaben)
10. [Für ein 16x2-LCD anpassen](#schritt-10-für-ein-16x2-lcd-anpassen)
11. [Als main.py speichern](#schritt-11-als-mainpy-speichern)
12. [Häufige Fehler](#häufige-fehler)

---

## Schritt 1: Leere Datei anlegen

1. Thonny starten, ESP32 per USB anstecken.
2. Unten rechts muss **„MicroPython (ESP32)“** stehen
   (sonst: [Schritt 9](ANLEITUNG.md#schritt-9-thonny-auf-den-esp32-umstellen)).
3. Menü **„Datei“** → **„Neu“**. Es öffnet sich ein leerer Reiter
   **„<unbenannt>“**.
4. Menü **„Datei“** → **„Speichern unter ...“** → **„Dieser Computer“** →
   Name **`mein_menue.py`** → **Speichern**.

> Speichere auf **„Dieser Computer“**. So bleibt die Datei auf dem PC, und
> mit **▶** läuft sie trotzdem auf dem ESP32.

---

## Schritt 2: Grundgerüst

Diese Zeilen stehen am Anfang **jedes** Programms mit `lcdlib`. Tippe sie
ab (oder kopiere sie) und drücke **▶**:

```python
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

lcdlib.print_at(0, 0, "MEIN PROGRAMM")
lcdlib.print_at(0, 1, "LÄUFT!")
```

*Auf dem LCD*
```
┌────────────────────┐
│MEIN PROGRAMM       │
│LÄUFT!              │
│                    │
│                    │
└────────────────────┘
```

| Zeile | Bedeutung |
|---|---|
| `import lcdlib` | Bibliothek laden |
| `lcdlib.init(...)` | LCD starten: Größe 20×4, Adresse `0x27`, SDA an GPIO 21, SCL an GPIO 22. Andere Adresse (z. B. `0x3F`)? Hier ändern. |
| `lcdlib.buttons(...)` | Die fünf Tasten festlegen – **einmal**, dann gelten sie für alle Menüs und Tastaturen |
| `lcdlib.print_at(x, y, text)` | Text an Spalte `x`, Zeile `y` (gezählt ab 0) |

**Nichts zu sehen?** Am blauen Drehregler hinten am LCD den Kontrast drehen.
Fehlermeldungen stehen unten in Thonny in der **Kommandozeile**.

---

## Schritt 3: Das erste Menü

Lösche die zwei `print_at`-Zeilen und schreibe stattdessen das Menü:

```python
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("START")
menu.add("NAME")
menu.add("ALTER")

auswahl = menu.run()

lcdlib.clear()
lcdlib.print_at(0, 0, "GEWÄHLT:")
lcdlib.print_at(0, 1, auswahl)
```

*Nach dem Start*
```
┌────────────────────┐
│     HAUPTMENÜ      │
│→START              │
│ NAME               │
│ ALTER              │
└────────────────────┘
```

*Einmal ↓ gedrückt*
```
┌────────────────────┐
│     HAUPTMENÜ      │
│ START              │
│→NAME               │
│ ALTER              │
└────────────────────┘
```

*Nach OK auf NAME*
```
┌────────────────────┐
│GEWÄHLT:            │
│NAME                │
│                    │
│                    │
└────────────────────┘
```

So funktioniert es:

- `menu = lcdlib.Menu("HAUPTMENÜ")` legt ein neues Menü an.
  `"HAUPTMENÜ"` ist die **Überschrift**. Ohne Text – `lcdlib.Menu()` – gibt
  es keine Überschrift, und schon die erste Zeile ist ein Menüpunkt.
- `menu.add("START")` fügt einen Menüpunkt hinzu.
- `menu.run()` **zeigt das Menü und wartet**, bis du OK drückst. Dann gibt
  es den Namen des gewählten Punkts zurück – hier landet er in `auswahl`.
- Das `↓` rechts unten heißt: Es gibt noch mehr Punkte darunter.

---

## Schritt 4: Menüpunkte, die etwas tun

Meistens soll ein Menüpunkt **etwas tun** und danach wieder ins Menü
zurückkehren. Dafür schreibst du eine **Funktion** mit `def` und gibst ihren
Namen bei `menu.add` an:

```python
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

def start():
    lcdlib.message("LOS GEHT'S!", seconds=2)

def info():
    lcdlib.message("MEIN ERSTES MENÜ", seconds=3)

def beenden():
    return lcdlib.EXIT

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("START", start)
menu.add("INFO", info)
menu.add("BEENDEN", beenden)

menu.run()

lcdlib.clear()
lcdlib.print_at(0, 0, "TSCHÜSS!")
```

*Das Menü*
```
┌────────────────────┐
│     HAUPTMENÜ      │
│→START              │
│ INFO               │
│ BEENDEN            │
└────────────────────┘
```

*OK auf START: die Funktion start() läuft*
```
┌────────────────────┐
│                    │
│    LOS GEHT'S!     │
│                    │
│                    │
└────────────────────┘
```

*Nach 2 Sekunden wieder im Menü*
```
┌────────────────────┐
│     HAUPTMENÜ      │
│→START              │
│ INFO               │
│ BEENDEN            │
└────────────────────┘
```

*OK auf BEENDEN*
```
┌────────────────────┐
│TSCHÜSS!            │
│                    │
│                    │
│                    │
└────────────────────┘
```

Wichtig:

- **Funktion ohne Klammern angeben:** `menu.add("START", start)` – **nicht**
  `start()`. Mit Klammern würde die Funktion sofort beim Programmstart
  laufen statt erst beim Drücken von OK.
- Die Zeilen in einer Funktion sind **eingerückt** (4 Leerzeichen, Thonny
  macht das nach dem `:` automatisch).
- Nach der Funktion kehrt das Menü **von selbst** zurück.
- Gibt eine Funktion `lcdlib.EXIT` zurück, **schließt** sich das Menü
  (hier: `beenden`). Danach läuft das Programm unter `menu.run()` weiter.
- `lcdlib.message(text, seconds=2)` zeigt eine Nachricht für 2 Sekunden.
  Mit `seconds=None` bleibt sie stehen, bis eine Taste gedrückt wird.

---

## Schritt 5: Untermenü mit Einstellungen

Ein Untermenü ist einfach **ein zweites Menü**, das du bei `menu.add` statt
einer Funktion angibst. Es muss **vor** dem Hauptmenü stehen. Den Eintrag
**Zurück** bekommt es automatisch. Soll man dort unbedingt etwas
auswählen, schreib `lcdlib.Menu("Titel", ZURÜCK=False)` – dann gibt es kein
Zurück.

In das Untermenü kommen hier zwei **Werte**, die man direkt im Menü
ändert:

```python
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

def start():
    lcdlib.message("LOS GEHT'S!", seconds=2)

def info():
    lcdlib.message("MEIN ERSTES MENÜ", seconds=3)

def beenden():
    return lcdlib.EXIT

einstellungen = lcdlib.Menu("EINSTELLUNGEN")
einstellungen.add_toggle("TON", True)
einstellungen.add_range("HELLIGKEIT", 80, 0, 100, step=10, unit="%")

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("START", start)
menu.add("EINSTELLUNGEN", einstellungen)
menu.add("INFO", info)
menu.add("BEENDEN", beenden)

menu.run()

lcdlib.clear()
lcdlib.print_at(0, 0, "TSCHÜSS!")
```

*OK auf EINSTELLUNGEN*
```
┌────────────────────┐
│   EINSTELLUNGEN    │
│→TON             AN │
│ HELLIGKEIT     80% │
│ Zurück             │
└────────────────────┘
```

*→ bei TON schaltet AUS, → bei HELLIGKEIT: 80 → 100 %*
```
┌────────────────────┐
│   EINSTELLUNGEN    │
│ TON            AUS │
│→HELLIGKEIT    100% │
│ Zurück             │
└────────────────────┘
```

| Befehl | Was es macht | Bedienung |
|---|---|---|
| `add_toggle("TON", True)` | Schalter AN/AUS, Startwert `True` = AN | OK, ← oder → schaltet um |
| `add_range("HELLIGKEIT", 80, 0, 100, step=10, unit="%")` | Zahl von 0 bis 100 in 10er-Schritten, Start 80 | ← kleiner, → größer, OK = großer Zähler |
| `add_list("MODUS", ["AUTO", "AUS"])` | Auswahl aus einer Liste | ← / → blättert |

Den aktuellen Wert liest du überall im Programm mit
`einstellungen.get_value("TON")` → `True` oder `False`,
`einstellungen.get_value("HELLIGKEIT")` → z. B. `100`.

---

## Schritt 6: Buchstabentastatur: Name eingeben

Jetzt soll man einen **Namen eintippen** können. Das macht
`lcdlib.input_text(...)`. Es öffnet die Buchstabentastatur, wartet, bis die
Eingabe fertig ist, und gibt den Text zurück.

Neu im Programm sind die Variable `name`, die Funktionen `name_eingeben` und
`name_anzeigen` und der Menüpunkt `NAME`:

```python
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

def start():
    lcdlib.message("LOS GEHT'S!", seconds=2)

def info():
    lcdlib.message("MEIN ERSTES MENÜ", seconds=3)

def beenden():
    return lcdlib.EXIT

name = ""

def name_eingeben():
    global name
    text = lcdlib.input_text("NAME", max_length=10, value=name)
    if text is not None:
        name = text

def name_anzeigen():
    return name

einstellungen = lcdlib.Menu("EINSTELLUNGEN")
einstellungen.add_toggle("TON", True)
einstellungen.add_range("HELLIGKEIT", 80, 0, 100, step=10, unit="%")

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("START", start)
menu.add("NAME", name_eingeben, status=name_anzeigen)
menu.add("EINSTELLUNGEN", einstellungen)
menu.add("INFO", info)
menu.add("BEENDEN", beenden)

menu.run()

lcdlib.clear()
lcdlib.print_at(0, 0, "TSCHÜSS!")
```

*Neuer Punkt NAME (noch leer)*
```
┌────────────────────┐
│     HAUPTMENÜ      │
│ START              │
│→NAME               │
│ EINSTELLUNGEN     ↓│
└────────────────────┘
```

*OK auf NAME: die Tastatur öffnet sich*
```
┌────────────────────┐
│NAME:_          0/10│
│ABCDEFGHIJKLMNOPQRST│
│UVWXYZÄÖÜß- ␣ ◄×    │
│                 -->│
└────────────────────┘
 ▲  hell hinterlegt (Zeile 2)
```

*M, A, X getippt*
```
┌────────────────────┐
│NAME:MAX_       3/10│
│ABCDEFGHIJKLMNOPQRST│
│UVWXYZÄÖÜß- ␣ ◄×    │
│                 -->│
└────────────────────┘
    ▲  hell hinterlegt (Zeile 3)
```

*--> ausgewählt*
```
┌────────────────────┐
│NAME:MAX_       3/10│
│ABCDEFGHIJKLMNOPQRST│
│UVWXYZÄÖÜß- ␣ ◄×    │
│                 -->│
└────────────────────┘
                  ▲▲▲  hell hinterlegt (Zeile 4)
```

*Zurück im Menü: rechts steht der Name*
```
┌────────────────────┐
│     HAUPTMENÜ      │
│ START              │
│→NAME           MAX │
│ EINSTELLUNGEN     ↓│
└────────────────────┘
```

**So tippst du:**

- Mit **↑ ↓ ← →** zum Buchstaben gehen – er ist **hell hinterlegt**.
- **OK** tippt ihn. Oben steht der Text, rechts daneben z. B. `3/10`
  (3 von höchstens 10 Zeichen).
- `␣` = Leerzeichen, `◄×` = letztes Zeichen löschen.
- **`-->`** und OK = **fertig**. Ein `<--` gibt es hier nicht, weil kein
  Tastatur-Bildschirm davor kommt. Mit `back=True` ist `<--` da und bricht ab.
- Am linken Rand springt **←** in **derselben Zeile** nach rechts (und **→** umgekehrt).

**Was im Code passiert:**

| Zeile | Bedeutung |
|---|---|
| `name = ""` | Hier wird der Name gespeichert (am Anfang leer) |
| `global name` | Die Funktion darf die Variable `name` von außen **ändern**. Ohne diese Zeile bleibt `name` leer! |
| `lcdlib.input_text("NAME", max_length=10, value=name)` | Tastatur mit Überschrift „NAME“, höchstens 10 Zeichen, der bisherige Name steht schon drin |
| `if text is not None:` | Nur nötig mit `back=True`: Abbruch mit `<--` gibt `None` – dann bleibt der alte Name |
| `status=name_anzeigen` | Das Menü zeigt rechts, was `name_anzeigen()` zurückgibt – also den Namen |

Weitere Möglichkeiten bei `input_text`:

| Angabe | Wirkung |
|---|---|
| `max_length=10` | höchstens 10 Zeichen |
| `min_length=3` | mindestens 3 Zeichen (sonst Hinweis statt Fertig) |
| `allow_empty=False` | leere Eingabe nicht erlaubt |
| `value="MAX"` | Text, der am Anfang schon drinsteht |
| `space=False` | keine Leertaste |

---

## Schritt 7: Zahlentastatur: Alter eingeben

Für Zahlen gibt es eine **eigene Tastatur** mit den Ziffern 0–9:
`lcdlib.input_number(...)`. Sie gibt eine **Zahl** zurück (kein Text) und
prüft den erlaubten Bereich.

Neu sind `alter`, `alter_eingeben`, `alter_anzeigen` und der Menüpunkt
`ALTER`:

```python
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

name = ""

def name_eingeben():
    global name
    text = lcdlib.input_text("NAME", max_length=10, value=name)
    if text is not None:
        name = text

def name_anzeigen():
    return name

alter = None

def alter_eingeben():
    global alter
    zahl = lcdlib.input_number("ALTER", min_value=1, max_value=99, value=alter)
    if zahl is not None:
        alter = zahl

def alter_anzeigen():
    if alter is None:
        return ""
    return str(alter)

def start():
    lcdlib.message("LOS GEHT'S!", seconds=2)

def info():
    lcdlib.message("MEIN ERSTES MENÜ", seconds=3)

def beenden():
    return lcdlib.EXIT

einstellungen = lcdlib.Menu("EINSTELLUNGEN")
einstellungen.add_toggle("TON", True)
einstellungen.add_range("HELLIGKEIT", 80, 0, 100, step=10, unit="%")

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("START", start)
menu.add("NAME", name_eingeben, status=name_anzeigen)
menu.add("ALTER", alter_eingeben, status=alter_anzeigen)
menu.add("EINSTELLUNGEN", einstellungen)
menu.add("INFO", info)
menu.add("BEENDEN", beenden)

menu.run()

lcdlib.clear()
lcdlib.print_at(0, 0, "TSCHÜSS!")
```

*4 und 2 getippt – rechts oben der erlaubte Bereich*
```
┌────────────────────┐
│ALTER:42_      1..99│
│0 1 2 3 4 5 6 7 8 9 │
│                  ◄×│
│                 -->│
└────────────────────┘
     ▲  hell hinterlegt (Zeile 2)
```

*Zurück im Menü*
```
┌────────────────────┐
│     HAUPTMENÜ      │
│ START              │
│ NAME               │
│→ALTER           42↓│
└────────────────────┘
```

- `min_value=1, max_value=99` – nur 1 bis 99 erlaubt. Tippst du z. B. 120
  und drückst `-->`, erscheint eine Meldung, und du kannst korrigieren.
  Das Programm bekommt **nie** einen falschen Wert.
- Rückgabe: eine Zahl (`int`). `None` nur mit `back=True` und Abbruch mit `<--`.
- `alter_anzeigen` macht aus der Zahl mit `str(alter)` einen Text, weil das
  Menü rechts Text anzeigt.
- Mit der Zahl kannst du rechnen, z. B. `alter + 1`.

*120 eingegeben und --> gedrückt: Meldung statt Fehler*
```
┌────────────────────┐
│MAX 99              │
│0 1 2 3 4 5 6 7 8 9 │
│                  ◄×│
│                 -->│
└────────────────────┘
                  ▲▲▲  hell hinterlegt (Zeile 4)
```

---

## Schritt 8: Eingaben benutzen – das fertige Programm

Jetzt benutzt `start()` den eingegebenen Namen und die Einstellung „TON“.
Das ist das **fertige Programm** – nur die Funktion `start` ist neu:

```python
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

name = ""

def name_eingeben():
    global name
    text = lcdlib.input_text("NAME", max_length=10, value=name)
    if text is not None:
        name = text

def name_anzeigen():
    return name

alter = None

def alter_eingeben():
    global alter
    zahl = lcdlib.input_number("ALTER", min_value=1, max_value=99, value=alter)
    if zahl is not None:
        alter = zahl

def alter_anzeigen():
    if alter is None:
        return ""
    return str(alter)

def start():
    if name == "":
        lcdlib.message("ERST NAME EINGEBEN", seconds=2)
        return
    lcdlib.message("HALLO " + name + "!", seconds=2)
    if einstellungen.get_value("TON"):
        print("Ton ist an")

def info():
    lcdlib.message("MEIN ERSTES MENÜ", seconds=3)

def beenden():
    return lcdlib.EXIT

einstellungen = lcdlib.Menu("EINSTELLUNGEN")
einstellungen.add_toggle("TON", True)
einstellungen.add_range("HELLIGKEIT", 80, 0, 100, step=10, unit="%")

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("START", start)
menu.add("NAME", name_eingeben, status=name_anzeigen)
menu.add("ALTER", alter_eingeben, status=alter_anzeigen)
menu.add("EINSTELLUNGEN", einstellungen)
menu.add("INFO", info)
menu.add("BEENDEN", beenden)

menu.run()

lcdlib.clear()
lcdlib.print_at(0, 0, "TSCHÜSS!")
```

*START ohne Namen*
```
┌────────────────────┐
│                    │
│ ERST NAME EINGEBEN │
│                    │
│                    │
└────────────────────┘
```

*START mit Namen LEA*
```
┌────────────────────┐
│                    │
│     HALLO LEA!     │
│                    │
│                    │
└────────────────────┘
```

*Das Menü mit Name und leerem Alter*
```
┌────────────────────┐
│     HAUPTMENÜ      │
│ START              │
│ NAME           LEA │
│→ALTER             ↓│
└────────────────────┘
```

Bei eingeschaltetem TON erscheint unten in Thonny „Ton ist an“ – dort siehst
du `print(...)`-Ausgaben.

**So geht es weiter:** Ersetze den Inhalt von `start()` durch dein eigenes
Programm, z. B. einen Reaktionstest, eine Messung oder ein Spiel.

---

## Schritt 9: Weitere Eingaben

Diese Befehle funktionieren genauso wie `input_text` und `input_number` –
einfach in eine Funktion schreiben und die Funktion ins Menü hängen:

| Befehl | Gibt zurück | Wofür |
|---|---|---|
| `lcdlib.input_password("PASSWORT")` | Text (Zeichen als `*` angezeigt) | Passwort |
| `lcdlib.input_pin("PIN", length=4)` | Text, z. B. `"0815"` | Geheimzahl |
| `lcdlib.input_number("TEMP", decimal=True)` | Kommazahl, z. B. `21.5` | Zahl mit Komma |
| `lcdlib.input_yes_no("SPEICHERN?")` | `True` / `False` | Ja/Nein-Frage |
| `lcdlib.input_option("FARBE", ["ROT", "GRÜN", "BLAU"])` | gewählter Eintrag | Auswahl aus einer Liste |

Beispiel:

```python
def farbe_waehlen():
    farbe = lcdlib.input_option("FARBE", ["ROT", "GRÜN", "BLAU"])
    lcdlib.message("GEWÄHLT: " + farbe, seconds=2)

def speichern():
    if lcdlib.input_yes_no("SPEICHERN?"):
        lcdlib.message("GESPEICHERT", seconds=2)
```

Mehrere Eingaben nacheinander (Name, Alter, …) mit **Zurück** zum vorherigen
Feld: `lcdlib.Form` – siehe [BEFEHLE.md → Eingaben und Formulare](BEFEHLE.md#7-eingaben-und-formulare).
Tastaturen mit eigenem Raster: `lcdlib.Keyboard` und `lcdlib.NumberKeyboard`
– siehe [BEFEHLE.md → Buchstabentastatur](BEFEHLE.md#5-buchstabentastatur).

---

## Schritt 10: Für ein 16x2-LCD anpassen

Nur die `init`-Zeile ändern:

```python
lcdlib.init(cols=16, rows=2, address=0x27, sda=21, scl=22)
```

Alles andere bleibt gleich – Menü und Tastaturen passen sich an. Auf 16×2
ist neben der Überschrift nur **ein** Menüpunkt zu sehen. Mit
`lcdlib.Menu()` ohne Überschrift sind es zwei:

```python
import lcdlib

lcdlib.init(cols=16, rows=2, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

menu = lcdlib.Menu()
menu.add("START")
menu.add("NAME")
menu.add("ALTER")
menu.run()
```

*16×2, Menü ohne Überschrift*
```
┌────────────────┐
│→START          │
│ NAME          ↓│
└────────────────┘
```

---

## Schritt 11: Als main.py speichern

Damit der ESP32 dein Programm **beim Einschalten von selbst** startet:
**„Datei“** → **„Speichern unter ...“** → **„MicroPython device“** → Name
**`main.py`**. Genauer: [Thonny-Anleitung, Schritt 17](ANLEITUNG.md#schritt-17-programm-beim-einschalten-automatisch-starten).

---

## Häufige Fehler

| Was passiert | Ursache | Lösung |
|---|---|---|
| Die Funktion läuft sofort beim Start, nicht erst bei OK | `menu.add("START", start())` – mit Klammern | ohne Klammern: `menu.add("START", start)` |
| `IndentationError` | Zeilen in einer Funktion nicht eingerückt | 4 Leerzeichen vor jede Zeile in der Funktion |
| `SyntaxError` bei `def` | Doppelpunkt vergessen | `def start():` – mit `:` am Ende |
| `NameError: name 'einstellungen' isn't defined` | Untermenü steht **unter** dem Hauptmenü | Untermenü **vor** `menu = lcdlib.Menu(...)` schreiben |
| Name bleibt leer | `global name` fehlt in der Funktion | `global name` als erste Zeile der Funktion |
| `TypeError` bei `"HALLO " + name` | `name` ist `None` (Abbruch mit `<--`, nur bei `back=True`) | vorher `if text is not None:` prüfen (wie in Schritt 6) |
| `TypeError` bei `"ALTER: " + alter` | Zahl und Text verbunden | `"ALTER: " + str(alter)` |
| Menü erscheint nicht | `menu.run()` vergessen | `menu.run()` ans Ende |
| Tasten reagieren nicht | falsche GPIO-Nummern | Pins in `lcdlib.buttons(...)` prüfen, Beispiel `03_tasten.py` testen |
| Menü springt beim Festhalten nicht weiter | Absicht: ein Schritt pro Loslassen | `lcdlib.step_on_release(False)` nach `lcdlib.buttons(...)` |

Alle Befehle: **[BEFEHLE.md](BEFEHLE.md)** · Weitere Beispiele mit
LCD-Bildern: **[SKIZZEN.md](SKIZZEN.md)**
