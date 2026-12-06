# Wie der Code funktioniert

Diese Seite erklärt den **gesamten Aufbau** von lcdlib: welche Datei was
macht, wie die Teile zusammenarbeiten und warum sie so gebaut sind. Sie ist
für alle gedacht, die die Bibliothek verstehen, erweitern oder Fehler
suchen wollen.

**Inhalt**
1. [Überblick in Schichten](#1-überblick-in-schichten)
2. [Der Weg eines Zeichens: von `print()` bis zum LCD](#2-der-weg-eines-zeichens)
3. [core – die LCD-Grundlage](#3-core--die-lcd-grundlage)
4. [input – Tasten und Raster-Cursor](#4-input--tasten-und-raster-cursor)
5. [menus – Ansichten, Navigator, Menüs, Tastaturen, Formulare, Seiten](#5-menus)
6. [ui – Widgets](#6-ui--widgets)
7. [utils – Hilfsfunktionen](#7-utils)
8. [transfer – WLAN-Übertragung](#8-transfer--wlan-übertragung)
9. [sd – SD-Karte](#9-sd--sd-karte)
10. [compat – andere Bibliotheken](#10-compat)
11. [pc – Empfänger am Computer](#11-pc--empfänger-am-computer)
12. [tools und tests – Entwickeln ohne Hardware](#12-tools-und-tests)
13. [Eine eigene Ansicht bauen](#13-eine-eigene-ansicht-bauen)
14. [Regeln für MicroPython im Code](#14-regeln-für-micropython-im-code)
15. [sound – Ton](#15-sound--ton)
16. [rtc – Uhrzeitmodul](#16-rtc--uhrzeitmodul)

---

## 1. Überblick in Schichten

```
 ┌───────────────────────────────────────────────────────────────┐
 │  Dein Programm:  import lcdlib                                │
 ├───────────────────────────────────────────────────────────────┤
 │  lcdlib/__init__.py   öffentliche Befehle (eine Fassade)      │
 ├──────────────┬──────────────┬──────────────┬──────────────────┤
 │ ui/widgets   │ menus/       │ transfer/    │ sd/              │
 │ Dialoge,     │ Menü, Tasta- │ WLAN, Senden │ Dateien, CSV,    │
 │ Fortschritt  │ tur, Formular│              │ Dateiauswahl     │
 ├──────────────┴──────┬───────┴──────────────┴──────────────────┤
 │ menus/screen.py     │ input/buttons.py, input/cursor.py       │
 │ Screen + Navigator  │ 5 Tasten, Raster-Cursor                 │
 ├─────────────────────┴─────────────────────────────────────────┤
 │ core/lcd.py      LCD-Objekt: Textcursor, Befehle, Fehler      │
 │ core/renderer.py Bildpuffer, Änderungserkennung, 8 CGRAM-Plätze│
 │ core/charset.py  Unicode -> LCD-Code (ä ö ü ß, Ä Ö Ü)          │
 │ core/glyphs.py   Pixelmuster (Ä, Rücktaste, Symbole, invers)   │
 │ core/driver.py   HD44780-Befehle, 4-Bit-Protokoll, PCF8574    │
 │ core/i2c.py      I²C-Bus erzeugen, Adresse suchen              │
 ├───────────────────────────────────────────────────────────────┤
 │ machine.I2C  (MicroPython)   bzw. tools/fake_machine (PC)     │
 └───────────────────────────────────────────────────────────────┘
```

Grundregel: **Jede Schicht kennt nur die darunter.** Der Treiber weiß
nichts von Menüs, der Renderer nichts von Tasten. `state.py` hält die drei
gemeinsamen Objekte (`lcd`, `buttons`, `nav`), damit nicht jedes Modul sie
herumreichen muss.

### Verzeichnis

```
lcdlib/
├── __init__.py        Fassade: init(), print(), Menu(), input_text() …
├── state.py           gemeinsames LCD, Tasten, Navigator
├── compat.py          I2cLcd / LiquidCrystal_I2C / CharLCD
├── core/
│   ├── errors.py      LCDError, Fehlermodus "print"/"raise"
│   ├── config.py      Standardeinstellungen und Prüfung
│   ├── i2c.py         create_i2c, scan, scan_i2c, find_lcd
│   ├── driver.py      HD44780 über PCF8574
│   ├── glyphs.py      5x8-Pixelmuster, Invertieren, Ersatzzeichen
│   ├── charset.py     Zeichentabellen A00/A02, Modi GERMAN/ROM/ASCII/CUSTOM
│   ├── renderer.py    Bildpuffer + Differenz-Übertragung
│   └── lcd.py         LCD-Klasse (Textcursor, Überlauf, Befehle)
├── input/
│   ├── buttons.py     Entprellen, Ereignisse PRESS/RELEASE/HOLD/REPEAT
│   └── cursor.py      Tastatur-Layouts und Raster-Navigation
├── menus/
│   ├── screen.py      Screen (Basisklasse) + Navigator (Stapel)
│   ├── menu.py        Menu, MenuItem
│   ├── keyboard.py    Keyboard, NumberKeyboard
│   ├── form.py        Form (mehrere Eingaben hintereinander)
│   └── pages.py       Page, open_page, next_page …
├── ui/widgets.py      message, confirm, progress, status, Timer …
├── utils/text.py      center, truncate, wrap …
├── utils/timing.py    ticks_ms, sleep_ms, Datum/Uhrzeit (PC + ESP32)
├── transfer/          wifi.py, client.py
├── sd/                manager.py, files.py, csv.py, ui.py, config.py
├── rtc/               calendar.py, chips.py, ui.py
└── sound/             notes.py, player.py, wav.py
```

---

## 2. Der Weg eines Zeichens

Was passiert bei `lcdlib.print_at(0, 1, "Grüße")`?

```
print_at(0,1,"Grüße")                         lcdlib/__init__.py
   └─ lcd.print_at → lcd.print                core/lcd.py
        ├─ charset.cells("Grüße")             core/charset.py
        │     G→0x47 r→0x72 ü→0xF5 ß→0xE2 e→0x65   (ROM A00)
        │     ("Ä" würde zum Namen "Ä" = eigenes Zeichen)
        ├─ renderer.put(x, y, zelle) …        core/renderer.py  (nur Puffer!)
        └─ lcd._flush()  (falls nicht hold())
             └─ renderer.flush()
                  ├─ _allocate(): benötigte eigene Zeichen auf die
                  │   8 CGRAM-Plätze verteilen (nur neue werden gesendet)
                  ├─ Zeile für Zeile buf mit shadow vergleichen
                  ├─ zusammenhängende geänderte Bereiche sammeln
                  ├─ driver.set_pos(start, y)      1 Befehl
                  └─ driver.write_data(bytes)      alle Zeichen am Stück
                        └─ PCF8574-Bytes in EINER i2c.writeto()
```

**Zellen im Puffer** sind entweder
- eine **Zahl** (fertiger LCD-Code aus dem ROM, z. B. `0x41` = "A"), oder
- ein **Name** (`"Ä"`, `"bs_l"`, `"inv:A"` …) für ein eigenes Zeichen. Erst
  beim Übertragen bekommt der Name einen der 8 Speicherplätze.

`shadow` merkt sich, was **wirklich** auf dem LCD steht. Nur Abweichungen
werden gesendet. Deshalb flackert nichts, und ein Menü kann bei jedem
Tastendruck komplett neu „gezeichnet“ werden – übertragen wird trotzdem
nur der Unterschied.

`hold()` / `release()` fassen viele Änderungen zu einer Übertragung zusammen.

---

## 3. core – die LCD-Grundlage

### `core/driver.py` – HD44780 über PCF8574
Der PCF8574 ist ein 8-Bit-Port. Jedes Bit hängt an einer LCD-Leitung
(Standard: P0=RS, P1=RW, P2=E, P3=Licht, P4–P7=D4–D7). Das LCD läuft im
**4-Bit-Modus**: ein Byte = zwei Halbbytes, jedes mit einem Puls auf E.

- `_nib` – beim Start berechnete Tabelle: Halbbyte → Portbits (berücksichtigt
  `pin_map`). Dadurch funktionieren auch anders verdrahtete Adapter
  (`pin_map="ALT"` oder ein Dict) ohne Mehraufwand.
- `_nibble_bytes()` – erzeugt für ein Halbbyte 2 Bytes (E=1, E=0).
  Ein Zeichen = 4 Bytes. `_send()` sammelt alles in einem `bytearray` und
  schickt es mit **einer** `writeto()`.
- `_out()` – sendet und wiederholt bei `OSError` (Wackelkontakt) bis zu
  `i2c_retries` Mal; danach `LCDError("Keine Antwort vom LCD …")`.
  `errors` zählt die Störungen.
- `init()` – die vom Datenblatt vorgeschriebene Startfolge
  (3× 0x30, dann 0x20 = 4-Bit, 0x28 = 2 Zeilen/5x8, Display aus, löschen,
  Eingabemodus).
- `set_pos()` – nutzt die Zeilenanfänge `0x00, 0x40, 0x14, 0x54`
  (bei 16×4: `0x00, 0x40, 0x10, 0x50`).
- `set_cgram()` – schreibt ein 8-Zeilen-Pixelmuster in einen der 8 Plätze.

### `core/i2c.py`
`create_i2c()` versucht Hardware-`I2C(0, …)` und fällt bei Problemen auf
`SoftI2C` zurück. `scan_i2c()` druckt die Geräte mit Erklärung
(`0x27 PCF8574 …`), `find_lcd()` sucht typische LCD-Adressen (0x20–0x27,
0x38–0x3F).

### `core/config.py`
Alle Einstellungen mit Standardwerten (`DEFAULTS`). `init(**settings)`
prüft unbekannte Namen und unsinnige Werte und meldet sie verständlich.

### `core/errors.py`
`LCDError` ist die einzige eigene Ausnahme. Im Modus `"print"` (Standard)
gibt `report()` die Meldung aus und – wenn möglich – auch auf dem LCD.
Mit `errors="raise"` wird nur die Ausnahme ausgelöst.

### `core/glyphs.py`
Pixelmuster (5×8) für alles, was das ROM nicht hat: Ä Ö Ü, `\` und `~`,
Rücktaste (`bs_l` + `bs_r` = ein breites ⌫), Leerzeichen-Symbol, Pfeile,
Balken für Fortschritt, Batterie, WLAN, Thermometer, Herz …
`get("inv:X")` erzeugt automatisch das **invertierte** Muster eines
beliebigen Zeichens – so entsteht die „helle Markierung“ in Tastaturen.
`FALLBACK` legt fest, was angezeigt wird, wenn alle 8 Plätze belegt sind
(z. B. `Ä → ä`).

### `core/charset.py`
Übersetzt Unicode in LCD-Codes. Modi:
- `GERMAN` (Standard): ä ö ü ß ° µ → ROM, Ä Ö Ü → eigene Zeichen
- `ROM`: nur ROM-Zeichen (Ä wird ä), keine eigenen Zeichen
- `ASCII`: nur 0x20–0x7D, Umlaute als ae/oe/ue
- `CUSTOM`: eigene Zuordnungen mit `map_char()`
`rom="A02"` schaltet auf die europäische Zeichentabelle um.

### `core/renderer.py`
Der Bildpuffer (siehe Abschnitt 2). Außerdem:
- `pinned[slot]` – mit `create_char()` reservierte Plätze, die die
  automatische Verwaltung nie anfasst.
- `_allocate()` – gibt nicht mehr benutzte Plätze frei und vergibt neue;
  wird ein Platz neu belegt, werden Zellen, die ihn noch anzeigen,
  erneut gesendet.
- `restore_slots()` / `invalidate()` – nach einem LCD-Neustart alles
  wiederherstellen (`lcdlib.reinit()`).

### `core/lcd.py`
Die Klasse `LCD` verbindet alles: Konfiguration prüfen, I²C erzeugen,
Adresse prüfen (mit hilfreicher Meldung), Treiber und Renderer anlegen.
Sie verwaltet den **Textcursor** (`x`, `y`) für `print()`, den Überlauf
(`cut`, `wrap`, `error`) und alle Einzelbefehle (Cursor, Licht, Scrollen,
eigene Zeichen, `command()`, `write()`). Direkte Befehle schalten in einen
„Rohmodus“; `redraw()` kehrt zum Puffer zurück.

---

## 4. input – Tasten und Raster-Cursor

### `input/buttons.py`
`Buttons.update()` wird regelmäßig aufgerufen (Polling) und erzeugt pro
Taste Ereignisse in einer Warteschlange:

Standard (`on_release = True`, `lcdlib.step_on_release(True)`):

```
Taste gedrückt ──(debounce_ms stabil)──► (noch nichts)
gehalten ≥ hold_ms ─────────────────────► HOLD     (einmal)
losgelassen ────────────────────────────► PRESS, dann RELEASE
```

So geht ein Menü genau einen Schritt weiter, wenn die Taste losgelassen
wird. Langes Halten scrollt nicht.

Mit `lcdlib.step_on_release(False)`:

```
Taste gedrückt ──(debounce_ms stabil)──► PRESS
gehalten ≥ hold_ms ─────────────────────► HOLD     (einmal)
gehalten ≥ repeat_delay, dann alle rate ► REPEAT   (wiederholt)
losgelassen ────────────────────────────► RELEASE
```

- `pressed(name)`, `held(name)` … sind Abfragen für eigene Schleifen.
- `inject(name)` / `lcdlib.press(name)` erzeugt künstliche Ereignisse
  (Tests, Fernbedienung über WLAN …).
- `waiting` zeigt an, dass gerade `wait()` läuft (für Tests/Simulator).
- Pull-up (Taste gegen GND) ist Standard, `pull="down"` für Tasten gegen 3,3 V.

### `input/cursor.py`
Tastaturen werden als **Text-Layout** beschrieben, z. B.
`"ABCDEFGHIJ{SP}{DEL}"`. `parse_layout()` macht daraus `Key`-Objekte mit
Position und Breite (`{DEL}` ist 2 Zeichen breit, `{<}`/`{>}` sind die
Pfeile `<--` und `-->`). `GridCursor` bewegt sich mit ↑↓←→ über die Tasten,
auch über unterschiedlich breite Tasten hinweg, und merkt sich die
Spalte (`pref_x`), damit man beim Hoch-/Runtergehen nicht „verrutscht“.

---

## 5. menus

### `menus/screen.py` – Screen und Navigator
Alles, was den ganzen Bildschirm belegt (Menü, Tastatur, Dialog, Seite …),
ist ein **Screen**:

| Methode | Aufgabe |
|---|---|
| `draw(lcd)` | in den Puffer zeichnen (immer komplett – der Renderer spart) |
| `handle(name, art)` | Taste verarbeiten, `True` = neu zeichnen |
| `tick(now)` | regelmäßig aufgerufen (Uhr, Live-Werte), `True` = neu zeichnen |
| `on(taste, funktion)` | eigene Funktion an eine Taste hängen |
| `close(ergebnis)` | Ansicht schließen, Ergebnis zurückgeben |

Der **Navigator** verwaltet einen **Stapel** von Screens:

```
run(menu)                 Stapel: [Hauptmenü]
  OK auf "EINSTELLUNGEN"  Stapel: [Hauptmenü, Untermenü]
  OK auf "NAME"           Stapel: [Hauptmenü, Untermenü, Tastatur]
  Tastatur fertig         Stapel: [Hauptmenü, Untermenü]   ← zurück
```

`step()` = ein Durchlauf: Tasten lesen → Ereignis an den obersten Screen →
geschlossene Screens entfernen → falls nötig neu zeichnen.
`run(screen)` ruft `step()` in einer Schleife auf, **bis dieser Screen
geschlossen ist**, und gibt sein Ergebnis zurück. Weil `run()`
verschachtelt aufgerufen werden darf, kann eine Menüfunktion einfach
`name = lcdlib.input_text("NAME")` schreiben – das sieht wie normaler,
blockierender Code aus.

Für Programme mit eigener Hauptschleife gibt es `lcdlib.update()`, das nur
einen `step()` macht (nicht blockierend).

**Energiesparen** (`set_idle`) sitzt ebenfalls im Navigator: `step()` merkt
sich die Zeit des letzten Tastenereignisses. Ist sie älter als `idle_ms`,
ruft er `sleep()` auf (Licht/Display aus oder eigene Funktion). Im
Schlafmodus filtert `_filter()` den nächsten Tastendruck heraus, weckt mit
`wake()` auf und verwirft auch das Halten/Loslassen dieser Taste – so löst
das Aufwecken nie versehentlich eine Menüfunktion aus.

### `menus/menu.py`
`Menu` zeigt Einträge (`MenuItem`), mit Titelzeile nur wenn ein Titel angegeben ist. Ein Eintrag kann eine
Funktion, ein Untermenü oder ein Wert sein; Untermenüs bekommen
automatisch „Zurück“. **Werte im Menü** (`add_toggle`, `add_list`,
`add_range`) sind normale `MenuItem`s mit `edit`-Art, aktuellem Wert in
`data` und Einstellungen in `opts`; `status_text()` zeigt dann den Wert
rechts an, `handle()` leitet ←/→/OK an `step_value()` weiter.
Modi: `scroll` (Liste läuft mit) oder `page`
(seitenweise, Anzeige „1/3“ rechts oben). Gibt eine Funktion `EXIT`
zurück, schließt das Menü.

### `menus/keyboard.py`
`_GridInput` ist die gemeinsame Basis: Eingabezeile oben, Raster darunter,
unterste Zeile `<--` und `-->`. `Keyboard` nutzt die Buchstaben-Layouts
(`LETTERS_20`, `LETTERS_16`), `NumberKeyboard` ein eigenes Zahlenraster mit
Bereichsprüfung (`min_value`, `max_value`), PIN-Modus und Dezimalpunkt.
Die markierte Taste wird invers gezeichnet (`"inv:X"`).

### `menus/form.py`
`Form` reiht Schritte (`Field`) aneinander: Text, Zahl, PIN, Auswahl,
Ja/Nein. `-->` geht zum nächsten, `<--` zum vorherigen Schritt (die Werte
bleiben erhalten). Am Ende optional eine Zusammenfassung zum Bestätigen.
Ergebnis: ein Dict `{name: wert}`.

### `menus/pages.py`
Seiten sind Screens mit Zeichenfunktion und optionaler Aktualisierung
(`refresh_ms`). `open_page`, `back`, `next_page`, `go_home`, `history`
bilden eine einfache App-Navigation; `set_pages([...])` macht aus einer
Liste eine mit ←/→ blätterbare Folge.

---

## 6. ui – Widgets

`ui/widgets.py` enthält kleine, fertige Bausteine. Zwei Arten:
- **Blockierende Dialoge** (eigener Screen): `message`, `alert`, `error`,
  `confirm`, `toggle`, `selector`, `counter`.
- **Anzeigen**, die nur zeichnen: `progress` (Balken mit Teilzeichen
  `bar1–bar4`), `Loading`, `value`, `status`, `temperature`, `battery`,
  `icon`, `Timer`, `clock`, `ScrollText` (Lauftext), `credits` (Abspann).

---

## 7. utils

- `utils/text.py`: `center`, `truncate`, `pad_left`, `pad_right`, `wrap`, `format_number` … (MicroPython hat
  kein `str.ljust`/`rjust`, darum eigene Funktionen).
- `utils/timing.py`: `ticks_ms`, `ticks_diff`, `sleep_ms` funktionieren
  gleich auf ESP32 und PC. `date_str()`/`time_str()` für CSV-Zeitstempel.
  Tests ersetzen die Uhr hier durch eine simulierte.

---

## 8. transfer – WLAN-Übertragung

- `transfer/wifi.py`: `connect()` zeigt den Fortschritt auf dem LCD,
  wartet höchstens `timeout_s`, gibt die IP oder `None` zurück.
  `sync_time()` holt die Uhrzeit per NTP.
- `transfer/client.py`: `send()` öffnet eine TCP-Verbindung zum PC und
  schickt **eine JSON-Zeile**:
  ```json
  {"device": "esp32-a1b2c3", "keys": ["Temperatur", "Feuchte"], "data": {"Temperatur": 22.5, "Feuchte": 48}}
  ```
  `keys` hält die Reihenfolge fest (MicroPython-Dicts sind ungeordnet).
  Der PC antwortet `OK`. `auto(intervall, funktion)` liefert einen
  `AutoSender` für die eigene Hauptschleife, `send_on_button()` sendet
  per Taste.

---

## 9. sd – SD-Karte

- `sd/manager.py`: `init()` probiert zuerst `machine.SDCard` (schnell,
  eingebaut) und dann den Treiber `sdcard.py`; hängt die Karte unter `/sd`
  ein. `folder="…"` benutzt stattdessen einen Ordner (Tests, interner
  Flash). `format()` fragt zweimal am LCD nach oder braucht
  `confirm="JA"`.
- `sd/files.py`: Dateien und Ordner (`write`, `append`, `read`, `listdir`, `tail`,
  `copy`, `rename`, `delete` …) mit verständlichen Fehlern.
- `sd/csv.py`: `CSVFile` und `log()` schreiben Excel-taugliche CSV
  (`;`, Dezimalkomma, Datum/Uhrzeit-Spalten).
- `sd/ui.py`: `choose_file()` (Dateiauswahl als Menü), `TextViewer` /
  `show_file()` (Text mit ↑↓ blättern), `show_info()`, `input_filename()`.

---

## 10. compat

`compat.py` enthält vier dünne Klassen, die Befehle anderer Bibliotheken
auf lcdlib abbilden (`I2cLcd`, `LiquidCrystal_I2C`, `CharLCD`,
`Character_LCD_I2C`). Sie
erzeugen ein normales lcdlib-LCD und tragen es in `state` ein – deshalb
funktionieren danach auch alle lcdlib-Befehle. Details und
Übersetzungstabellen: [VERGLEICH.md](VERGLEICH.md).

---

## 11. pc – Empfänger am Computer

`pc/receiver.py` ist ein reines Python-Programm ohne Zusatzpakete:
- `serve()` wartet auf TCP-Verbindungen, liest JSON-Zeilen und antwortet `OK`.
- `CsvStore` schreibt `messdaten.csv` mit `utf-8-sig` (damit Excel Umlaute
  erkennt), `;` und Dezimalkomma. Feste Spalten kommen aus
  `receiver_config.json`/`--columns`; `Datum`, `Uhrzeit`, `Gerät`, `IP`
  werden automatisch gefüllt. Mit `--add-new-columns` wachsen unbekannte
  Werte als neue Spalten an.
- Schutz: Nachrichten werden geprüft (ungültige → `ERR`), Zeilen über
  64 KB werden abgelehnt, und Text, der mit `= + - @` beginnt, bekommt ein
  `'` davor, damit Excel ihn nicht als Formel ausführt.
- `pc/send_test.py` schickt Testdaten ohne ESP32.

---

## 12. tools und tests

| Datei | Zweck |
|---|---|
| `tools/fake_machine.py` | Ersatz für `machine`: `I2C`, `Pin`, `SPI` und **`HD44780Emu`**, ein LCD-Emulator, der die echten I²C-Bytes dekodiert (4-Bit-Protokoll, DDRAM, CGRAM, Cursor, Licht, `pin_map`, Störungen) |
| `tools/fake_network.py` | Ersatz für `network` (WLAN) |
| `tools/simulator.py` | lcdlib-Programme im Terminal ausprobieren |
| `tools/benchmark.py` | Vergleich mit der klassischen Methode |
| `tools/skizzen.py` | erzeugt `docs/SKIZZEN.md`: führt jedes Code-Beispiel im Emulator aus und zeichnet den echten LCD-Inhalt |
| `tools/anleitung_bilder.py` | zeichnet die Windows-Bilder für `docs/ANLEITUNG.md` und `docs/ANLEITUNG_CMD.md` (SVG in `docs/bilder/`) |
| `tests/test_timing.py` | prüft alle Wartezeiten gegen das HD44780-Datenblatt (bei 100 und 400 kHz) |
| `tests/test_keyboard_reach.py` | jede Taste jeder Tastatur nur mit Pfeilen erreichbar, sichtbar markiert, korrekt eingegeben |
| `tests/test_buttons_mixed.py` | keine alten Tastendrücke zwischen eigenen Schleifen und Menüs |
| `tests/test_fuzz.py` | Zufallstest: tausende zufällige Befehle in 6 Displaygrößen, Emulator muss immer dem erwarteten Text entsprechen |
| `tests/test_sizes.py` | alle Oberflächen auf 8×2 bis 40×2 |
| `tests/test_receiver_robust.py` | Empfänger gegen kaputte Daten und Excel-Formel-Injektion |
| `tools/build_mpy.py` | alle Dateien mit `mpy-cross` kompilieren, `package.json` für mip erzeugen |
| `tools/install_windows.bat`, `tools/install.sh` | Bibliothek auf den ESP32 kopieren |

Die Tests (`tests/`, `pytest`) prüfen **was wirklich auf dem LCD stehen
würde** – nicht nur, ob Funktionen ohne Fehler laufen. `conftest.py`
stellt das Fixture `rig` bereit: Emulator, simulierte Uhr und ein
Tasten-Skript, das während blockierender Aufrufe (z. B. `menu.run()`)
abgespielt wird:

```python
def test_beispiel(rig):
    m = lcdlib.Menu("TEST")
    m.add("A", lambda: lcdlib.EXIT)
    rig.keys("ok")                 # wird während run() "gedrückt"
    m.run()
    assert rig.screen()[0].strip() == ""
```

---

## 13. Eine eigene Ansicht bauen

```python
import lcdlib

class Zaehler(lcdlib.Screen):
    def __init__(self):
        lcdlib.Screen.__init__(self)
        self.n = 0
        self.repeat_keys = ("up", "down")      # beim Halten wiederholen

    def draw(self, lcd):
        lcd.renderer.text(0, 0, "ZÄHLER")
        lcd.renderer.text(0, 1, "Wert: {}".format(self.n))

    def handle(self, name, kind):
        if name == "up":
            self.n += 1
            return True                        # neu zeichnen
        if name == "down":
            self.n -= 1
            return True
        if name == "ok":
            self.close(self.n)                 # Ergebnis zurückgeben
            return True
        return False

wert = lcdlib.run(Zaehler())
```

`draw()` zeichnet immer den kompletten Inhalt in den Puffer – der Renderer
überträgt nur, was sich geändert hat.

---

## 14. Regeln für MicroPython im Code

Damit alles auf dem ESP32 läuft, hält sich der Code an diese Regeln
(geprüft durch `mpy-cross` und die Tests):

- Kein `str.ljust/rjust`, kein `os.path`, keine f-Strings mit `=`,
  keine `dataclasses`/`typing`/`enum`.
- Reihenfolge nie von einem `dict` abhängig machen → Listen von Paaren.
- Große Module erst bei Bedarf importieren (`from .menus.menu import Menu`
  innerhalb der Funktion) → weniger RAM für einfache Programme.
- Zeit nur über `utils/timing.py` (`ticks_ms`/`ticks_diff`), damit
  Überläufe des Zählers richtig behandelt werden.
- Daten für I²C als `bytearray` sammeln und in einem Stück senden.

---

## 15. sound – Ton

- `sound/notes.py`: wandelt Notenschrift (`"C4 E4 G4:2"`) und RTTTL in eine
  Liste `[(Hz, ms), ...]` um; 0 Hz = Pause. Enthält die eingebauten Töne
  (`EFFECTS`).
- `sound/player.py`: zwei Ausgänge mit gleicher Schnittstelle –
  `PWMOut` (Rechteck über `machine.PWM`, Lautstärke über das
  Tastverhältnis) und `I2SOut` (`machine.I2S`, 16 Bit). `Player` spielt
  eine Tonfolge ab:
  - **PWM:** zu jedem Notenende wird die nächste Frequenz gesetzt. Das
    Notenende wird aus dem vorigen Ende berechnet, nicht aus „jetzt“ –
    so läuft das Tempo nicht weg, auch wenn die Abfrage mal später kommt.
  - **I2S:** aus der Tonfolge werden Sinus-Blöcke erzeugt (eine passende
    Anzahl Perioden, die sich ohne Knacken wiederholen lässt). Es werden
    nur ca. 100 ms im Voraus in den I2S-Puffer geschrieben, damit
    `write()` nicht blockiert und `stop()` sofort wirkt.
- `sound/wav.py`: liest den RIFF-Kopf (überspringt unbekannte Teile) und
  liefert die Daten in 2-KB-Stücken. 8-Bit-Dateien werden auf 16 Bit
  umgerechnet, die Lautstärke bei 16 Bit mit `I2S.shift()` gesenkt.
- `sound/__init__.py`: öffentliche Befehle, Prüfung der Pins (auch gegen
  Tasten und LCD) und `feedback()`.
- **Hintergrund:** `Buttons.update()` ruft am Ende alle Funktionen aus
  `state.buttons.hooks` auf. `sound` trägt dort `sound.update` ein. Weil
  alle Menüs, `lcdlib.update()` und `lcdlib.sleep_ms()` die Tasten
  abfragen, läuft der Ton überall mit, ohne Timer oder Threads.
- **Rückmeldung:** `Buttons.on_event` (Tastendruck), `state.notify()`
  (aus `alert()`/`error()`) und der Haken in `core/errors.report()`
  lösen die Klick- und Fehlertöne aus.
- Tests: `tests/test_sound.py` mit simuliertem `PWM`/`I2S` aus
  `tools/fake_machine.py` (prüft Frequenzen, Zeiten, Sinus-Bytes, WAV-Bytes).

---

## 16. rtc – Uhrzeitmodul

- `rtc/calendar.py`: Datum rechnen ohne `datetime` (fehlt in MicroPython):
  Tage seit 1970 hin und zurück, Wochentag, Schaltjahre, Prüfung eines
  Zeit-Tupels mit deutschem Fehlertext, EU-Sommerzeit
  (`standard_to_local`, `local_to_standard`).
- `rtc/chips.py`: Treiber für DS3231, DS1307 und PCF8563 über
  `readfrom_mem`/`writeto_mem` (BCD-Register). `detect()` unterscheidet
  DS3231 und DS1307 (beide 0x68): Der DS3231 hat nur 19 Register und
  beginnt danach wieder bei 0 – bei 22 gelesenen Bytes wiederholen sich
  also die ersten drei.
- `rtc/ui.py`: `SetClockScreen` (Felder Tag, Monat, Jahr, Stunde, Minute;
  der Tag wird gekürzt, wenn der Monat weniger Tage hat).
- `rtc/__init__.py`: öffentliche Befehle. Das Modul speichert immer die
  **Normalzeit**; `now()` rechnet die Sommerzeit dazu, `set()` wieder ab.
  So stimmt die Umstellung auch, wenn der ESP32 in dieser Nacht aus war.
- **Systemuhr:** `sync_system()` stellt `machine.RTC()`; ein Haken in
  `state.buttons.hooks` stellt sie alle 10 Minuten nach.
- Tests: `tests/test_rtc.py` mit `RTCChipEmu` aus `tools/fake_machine.py`
  (echte Registerbelegung, Zeit läuft mit der Testuhr); der Kalender wird
  gegen Pythons `datetime` für 1999–2101 geprüft.
