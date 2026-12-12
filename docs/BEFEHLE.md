# Vollständige Befehlsliste – lcdlib

Alle Befehle werden mit `import lcdlib` verwendet. Koordinaten sind immer
**x = Spalte**, **y = Zeile**, beide ab **0**.
Tasten heißen immer `"up"`, `"down"`, `"left"`, `"right"`, `"ok"`.

---

## 1. Initialisierung und Konfiguration

| Befehl | Aufgabe |
|---|---|
| `init(cols=20, rows=4, address=0x27, sda=21, scl=22, required=True, **einstellungen)` | LCD starten. `address=None` sucht automatisch. Mehrfach aufrufbar. `required=False`: Fehlt das LCD, läuft das Programm ohne Anzeige weiter (Ton, Tasten, Listen, Uhr gehen). |
| `add_lcd(cols=16, rows=2, address=None, sda=None, scl=None, **einstellungen)` | **Weiteres LCD** anmelden, gibt es zurück: `lcd2 = lcdlib.add_lcd(16, 2, address=0x26)`. Ohne `sda`/`scl` am selben Bus wie das erste – dann braucht es eine **andere Adresse** (Lötbrücken A0–A2). `address=None` sucht eine freie |
| `use(lcd)` | Aktives LCD wechseln (`lcd2` oder Nummer `1`, `2` …). Alle `lcdlib.`-Befehle, Menüs und Meldungen gehen danach dorthin. Gibt das vorher aktive LCD zurück |
| `get_lcds()` | Liste aller LCDs (`[lcd1, lcd2, …]`) |
| `deinit(clear=True, backlight_off=False)` | Verbindung zu **allen** LCDs beenden |
| `config(**einstellungen)` | Einstellungen zur Laufzeit ändern, gibt alle Einstellungen zurück |
| `scan_i2c(sda=21, scl=22)` | I²C-Geräte suchen und anzeigen (gibt Adressliste zurück) |
| `get_address()` | I²C-Adresse des LCDs |
| `get_size()` | `(spalten, zeilen)` |
| `width()` / `height()` | Spalten / Zeilen |
| `lcd()` | LCD-Objekt (objektorientierte Nutzung) |
| `buttons(up, down, left, right, ok, pull="up", active_low=None, debounce=None, **weitere)` | Die fünf Tasten (GPIO-Nummern) **einmal** festlegen. Weitere Tasten z. B. `back=14` |
| `set_debounce(ms)` | Entprellzeit (Standard 30 ms) |
| `step_on_release(on=True)` | **Standard `True`:** Menüs, Tastaturen usw. gehen erst beim **Loslassen** einer Taste einen Schritt weiter, Halten scrollt nicht. `False` = schon beim Drücken, mit Wiederholung beim Halten. Eine Taste, die beim Öffnen eines Menüs/Fensters **noch gedrückt** ist (z. B. OK aus einer eigenen Reaktions-Schleife), zählt dort erst nach Loslassen und erneutem Drücken |
| `set_repeat(delay_ms, rate_ms, enabled=True, hold_ms=None)` | Tastenwiederholung beim Halten (wirkt nur bei `step_on_release(False)`) |
| `set_idle(sekunden, action="backlight", on_wake=None)` | Energiesparen: nach Zeit ohne Taste Licht aus (`"display"` = Display auch aus, oder eigene Funktion). Erster Tastendruck weckt nur. `0` = aus |
| `is_sleeping()` / `wake()` | Energiesparmodus abfragen / sofort aufwecken |

### Einstellungen für `init()` / `config()`

| Name | Standard | Bedeutung |
|---|---|---|
| `cols`, `rows` | 20, 4 | Displaygröße: 16×2 oder 20×4 (auch 16×4, 20×2, 8×2, 16×1, 40×2) |
| `address` | `0x27` | I²C-Adresse (`None` = automatisch) |
| `sda`, `scl` | 21, 22 | ESP32-Pins |
| `i2c_freq` | 100000 | I²C-Takt. Der PCF8574 ist laut Datenblatt nur für 100 kHz spezifiziert; 400000 funktioniert oft, liegt aber außerhalb der Spezifikation |
| `i2c_bus` | 0 | Hardware-I²C-Nummer |
| `backlight` | `True` | Beleuchtung beim Start |
| `cursor`, `blink` | `False` | Hardwarecursor sichtbar / blinkend |
| `autoscroll` | `False` | HD44780-Autoscroll |
| `charset` | `"GERMAN"` | Zeichensatz: `GERMAN`, `ROM`, `ASCII`, `CUSTOM` |
| `rom` | `"A00"` | Zeichen-ROM des LCDs: `A00` (meist) oder `A02` |
| `overflow` | `"cut"` | Zu langer Text: `"cut"` abschneiden, `"wrap"` umbrechen, `"error"` Fehler |
| `errors` | `"print"` | Fehler: `"print"` melden und weiterlaufen, `"raise"` Ausnahme |
| `check_address` | `True` | Beim Start prüfen, ob das LCD antwortet |
| `pin_map` | `None` | Andere Adapter-Verdrahtung: `"STANDARD"`, `"ALT"` oder Dict `{"rs":0,"rw":1,"en":2,"bl":3,"d4":4,"d5":5,"d6":6,"d7":7}` |
| `backlight_active_low` | `False` | Beleuchtung leuchtet bei 0 statt 1 (manche Adapter) |
| `i2c_retries` | 2 | Wiederholungen bei I²C-Störung, danach klare Fehlermeldung |

---

## 2. LCD-Befehle (normale LCD-Programmierung)

| Befehl | Aufgabe |
|---|---|
| `clear()` | Display löschen, Cursor auf (0, 0) |
| `home()` | Cursor auf (0, 0) |
| `print(*werte, sep=" ")` | Text an der Cursorposition schreiben (wie `print`) |
| `print_at(x, y, *werte)` | Text ab Spalte x in Zeile y |
| `print_number(zahl, decimals=None, x=None, y=None, width=None, align="right")` | Zahl ausgeben |
| `print_line(y, text, align="left")` | Ganze Zeile schreiben (Rest wird gelöscht) |
| `print_center(y, text)` / `print_right(y, text)` | Zeile zentriert / rechtsbündig |
| `print_wrap(text, y=0)` | Text wortweise auf mehrere Zeilen verteilen |
| `clear_line(y)` / `clear_area(x, y, breite)` | Zeile / Bereich löschen |
| `set_cursor(x, y)` / `get_cursor()` | Cursor setzen / abfragen |
| `cursor_on()` / `cursor_off()` | Hardwarecursor (Unterstrich) ein/aus |
| `cursor_blink(True/False)` | Blinkender Blockcursor |
| `display_on()` / `display_off()` | Anzeige ein/aus (Inhalt bleibt) |
| `backlight_on()` / `backlight_off()` / `backlight(an)` | Beleuchtung |
| `scroll_left(n=1)` / `scroll_right(n=1)` | Gesamten Inhalt verschieben |
| `autoscroll(True/False)` | HD44780-Autoscroll |
| `left_to_right()` / `right_to_left()` | Schreibrichtung |
| `create_char(platz, muster)` | Eigenes Zeichen in Platz 0..7 (8 Zeilen à 5 Bit) |
| `free_char(platz)` | Reservierten Platz freigeben |
| `write_char(code, x=None, y=None)` | Zeichen per Code ausgeben (0..7 eigene Zeichen) |
| `define_glyph(name, muster)` | Benanntes eigenes Zeichen (Platz wird automatisch vergeben) |
| `write_glyph(name, x=None, y=None)` | Benanntes/eingebautes Zeichen ausgeben |
| `glyph_names()` | Liste eingebauter Symbole |
| `set_charset(modus, rom=None)` | Zeichensatz wechseln |
| `map_char(zeichen, ziel)` | Eigene Zuordnung: ROM-Code oder Glyphenname, z. B. nach `define_glyph("euro", ...)`: `map_char("€", "euro")` |
| `command(byte)` | **Direktes** HD44780-Kommando (Low-Level) |
| `write(daten)` | **Direkte** Datenübertragung (Zeichencodes) |
| `redraw()` | Display komplett neu übertragen |
| `flush()` | Gesammelte Änderungen sofort senden |
| `hold()` / `release()` | Ausgaben sammeln und gemeinsam senden |
| `reinit()` | Controller neu starten (z. B. nach Wackelkontakt), Inhalt wiederherstellen |

**Sonderzeichen direkt im Text:** `ä ö ü ß ° µ → ←` kommen aus dem LCD,
`Ä Ö Ü ↑ ↓ ♥ ✓` erzeugt lcdlib automatisch als eigene Zeichen
(z. B. `lcdlib.print_at(0, 3, "↑Essen ↓Bett")`).

**Eingebaute Symbole** (`write_glyph` / `icon`): `heart`, `bell`, `lock`,
`check`, `wifi`, `thermo`, `deg`, `up`, `down`, `bat0`…`bat5`, `bar1`…`bar4`,
`space`, `bs_l`/`bs_r` (Rücktaste), `Ä`, `Ö`, `Ü`.

---

## 3. Tasten

| Befehl | Aufgabe |
|---|---|
| `button_pressed(name)` | `True`, wenn seit der letzten Abfrage gedrückt (bei `step_on_release(True)` erst nach dem Loslassen). Jeder Druck zählt nur **einmal**: Was ein Menü schon benutzt hat, meldet `button_pressed()` nicht noch einmal – und umgekehrt |
| `button_released(name)` | `True`, wenn losgelassen |
| `button_held(name, ms=None)` | `True`, solange gedrückt (optional mindestens `ms`) |
| `button_repeat(name)` | `True` beim Drücken und bei jeder Wiederholung (Wiederholung nur bei `step_on_release(False)`) |
| `get_button()` | Zuletzt gedrückte Taste oder `None` |
| `wait_button(names=None, timeout_ms=None)` | Auf Tastendruck warten |
| `wait_ok(timeout_ms=None)` | Auf OK warten |
| `buttons.update()` | Tasten einlesen (macht die Bibliothek normalerweise selbst) |
| `on_button(name, funktion)` | Globale Funktion für eine Taste |
| `press(name)` | Tastendruck simulieren (z. B. aus dem REPL) |
| `update()` | **Ein** Durchlauf ohne Warten (für eigene Hauptschleifen) |
| `sleep_ms(ms)` | Warten, Tasten werden weiter gelesen |

Ereignisarten: `lcdlib.PRESS`, `RELEASE`, `HOLD`, `REPEAT`.

---

## 4. Auswahlmenüs

```python
menu = lcdlib.Menu("HAUPTMENÜ", mode="scroll", show_title=None, cursor="arrow",
                   wrap=True, back_item="Zurück", align="left", refresh_ms=0,
                   scroll_marks=True, exit_on_left=False)
```

| Befehl | Aufgabe |
|---|---|
| `Menu(titel, ...)` | Neues Menü. Mit `titel` gibt es eine Überschrift, ohne (`Menu()`) sind alle Zeilen Menüpunkte |
| `menu.add(name, ziel=None, symbol=None, status=None, enabled=True, value=None, at=None)` | Menüpunkt. `ziel`: Funktion, Untermenü, Seite oder `None` (dann gibt `run()` den Namen/`value` zurück) |
| `menu.remove(name_oder_nr)` | Menüpunkt entfernen |
| `menu.clear()` | Menü leeren |
| `menu.rename(alt, neu)` | Umbenennen |
| `menu.enable(name, True/False)` / `menu.disable(name)` | (De)aktivieren – deaktivierte werden übersprungen |
| `menu.set_status(name, status)` | Status rechts (Text, `True`/`False` = AN/AUS, oder Funktion) |
| `menu.set_symbol(name, symbol)` | Symbol vor dem Namen |
| `menu.run()` | Menü starten (wartet), gibt Wert zurück |
| `menu.open()` | Menü öffnen (in einem laufenden Programm ohne Warten) |
| `menu.close()` | Menü schließen |
| `menu.back()` | Zurück zum vorherigen Menü |
| `menu.select()` | Ausgewählten Punkt ausführen |
| `menu.set_cursor(name_oder_nr)` | Auswahl setzen |
| `menu.get_selected()` | Ausgewählter Eintrag |
| `menu.set_title(text)` | Titel ändern |
| `menu.set_show_title(True/False/None)` | Überschrift zeigen / weglassen / automatisch (an, wenn ein Titel angegeben ist). Ohne Überschrift stehen schon in der **ersten Zeile** Menüpunkte |
| `menu.set_mode("scroll"/"page")` | Scroll- oder Seitenmodus |
| `menu.refresh()` | Neu zeichnen |
| `menu.on_event(ereignis, funktion)` | `"select"`, `"enter"`, `"back"`, `"change"`, `"page_change"` |
| `menu.on(taste, funktion)` | Taste mit eigener Funktion belegen |
| `menu.add_toggle(name, wert=False, on_change=None, on="AN", off="AUS")` | Schalter direkt im Menü (OK, ← oder → schaltet) |
| `menu.add_list(name, optionen, wert=None, on_change=None, wrap=True)` | Auswahlliste im Menü (←/→ blättert) |
| `menu.add_range(name, wert, min_value, max_value, step=1, unit="", on_change=None, decimals=None, wrap=False)` | Zahl im Menü (←/→ ändert, Halten = schnell nur bei `step_on_release(False)`, OK = großer Zähler-Dialog) |
| `menu.get_value(name)` / `menu.set_value(name, wert)` | Wert eines Schalters/einer Liste/Zahl lesen/setzen |
| `menu.values()` | Alle Werte als Liste `[(name, wert), ...]` |

- Bedienung: ↑/↓ wählen, OK oder → öffnen, ← zurück. Im Seitenmodus blättern ←/→.
- Untermenüs bekommen automatisch einen Eintrag **Zurück**.
- **Ohne Zurück:** `lcdlib.Menu("Wähle deine Anzahl!", ZURÜCK=False)` – kein
  Zurück-Eintrag, und ← geht auch nicht zurück (man muss etwas auswählen).
  Eigener Text: `ZURÜCK="Abbrechen"`. Statt `ZURÜCK=` geht auch `Zurück=`.
- Steht die Auswahl auf einem Wert (`add_toggle/list/range`), ändern ←/→ den Wert
  (statt zurück/öffnen). `on_change(neuer_wert)` wird bei jeder Änderung aufgerufen.
- Eine Menüfunktion, die `lcdlib.EXIT` zurückgibt, schließt das Menü.
- Überschrift: Wird ein Titel angegeben, steht er in der ersten Zeile.
  Ohne Titel ist die erste Zeile schon ein Menüpunkt (auf 20x4 passen dann
  4 statt 3 Punkte auf den Bildschirm):

  ```python
  menu = lcdlib.Menu("HAUPTMENÜ")   # mit Überschrift
  menu = lcdlib.Menu()              # ohne Überschrift
  ```

  Titel angeben, aber trotzdem nicht anzeigen:
  `show_title=False` oder `menu.set_show_title(False)`.
- Cursorarten: `"arrow"` (→), `"block"` (blinkender Block), `"custom:*"` (eigenes Zeichen).

---

## 5. Buchstabentastatur

```python
kb = lcdlib.Keyboard("NAME", value="", max_length=None, min_length=0,
                     allow_empty=True, space=True, delete=True, password=False,
                     cursor="invert", wrap=True, layout=None)
aktion, text = kb.run()      # aktion: "next" (-->) oder "prev" (<--)
```

| Befehl | Aufgabe |
|---|---|
| `Keyboard(titel, ...)` | Tastatur erstellen |
| `keyboard.run()` | Starten |
| `keyboard.set_layout(zeilen)` | Eigenes Raster (siehe unten) |
| `keyboard.set_value(text)` / `get_value()` | Anfangstext / Text abfragen |
| `keyboard.set_max_length(n)` | Maximale Länge |
| `keyboard.set_cursor(zeichen)` | Startauswahl: `"A"`, `"delete"`, `"space"`, `"prev"`, `"next"` |
| `keyboard.set_delete(True/False)` | Löschtaste ein/aus |
| `keyboard.set_space(True/False)` | Leertaste ein/aus |
| `keyboard.refresh()` | Neu zeichnen |
| `keyboard.on_change = funktion` | Wird bei jeder Änderung mit dem Text aufgerufen |

**Raster 20×4** (die gewählte Taste wird hell hinterlegt/invertiert):

```
NAME:MAX_       3/10
ABCDEFGHIJKLMNOPQRST
UVWXYZÄÖÜß- ␣ ⌫
<--              -->
```

**Raster 16×2** (die Tastenzeilen scrollen):
`ABCDEFGHIJKLMNOP` / `QRSTUVWXYZÄÖÜß-␣` / `<--  ⌫      -->`

- `␣` = Leerzeichen, `⌫` = Löschen (Rücktaste aus Strichen, 2 Zellen)
- `<--` = zurück zum vorherigen Tastatur-Bildschirm (die Eingabe des verlassenen
  Bildschirms wird zurückgesetzt). Gibt es keinen davor, fehlt `<--`
  (`input_text`/`input_number` einzeln, 1. Schritt im `Form`). `back=True` zeigt es trotzdem: dann Abbruch.
- `-->` = nächster Schritt (einzeln: fertig)
- ← / → am Rand: weiter in **derselben Zeile** auf der anderen Seite.
- Eigenes Layout: Zeichen = Taste, Leerzeichen = leer (nicht auswählbar),
  `{SP}` Leertaste, `{DEL}` Löschen, `{<}` zurück, `{>}` weiter.

---

## 6. Zahlentastatur (eigenes Modul)

```python
nk = lcdlib.NumberKeyboard("ALTER", value=None, min_value=None, max_value=None,
                           max_length=None, min_length=0, decimal=False,
                           allow_empty=False, as_string=False, password=False)
```

| Befehl | Aufgabe |
|---|---|
| `NumberKeyboard(titel, ...)` | Zahlentastatur erstellen |
| `number.run()` | Starten → `("next", zahl)` / `("prev", zahl)` |
| `number.set_layout(zeilen)` | Eigenes Raster (`{-}` Vorzeichen, `{.}` Komma zusätzlich) |
| `number.set_value(wert)` / `get_value()` | Anfangswert / Zahl abfragen |
| `number.set_min(v)` / `set_max(v)` | Mindest- / Höchstwert |
| `number.set_max_length(n)` | Maximale Ziffern |
| `number.set_delete(True/False)` | Löschtaste |
| `number.refresh()` | Neu zeichnen |

**Raster 20×4:**
```
ALTER:12_      1..99
0 1 2 3 4 5 6 7 8 9
- .               ⌫      (- nur bei min_value < 0, . nur bei decimal=True)
<--              -->
```
Ungültige Eingaben (zu klein, zu groß, leer) werden beim Bestätigen
gemeldet und **nicht** an das Programm übergeben.

---

## 7. Eingaben und Formulare

| Befehl | Aufgabe |
|---|---|
| `input_text(titel, max_length=None, value="", min_length=0, allow_empty=True, space=True, password=False)` | Text → `str` oder `None` (Abbruch) |
| `input_password(titel, max_length=None, min_length=1)` | Verdeckte Eingabe |
| `input_number(titel, min_value=None, max_value=None, max_length=None, value=None, decimal=False, allow_empty=False)` | Zahl → `int`/`float` oder `None` |
| `input_pin(titel="PIN", length=4)` | PIN als Text (`"0815"`) |
| `input_yes_no(frage, default=True)` | `True`/`False` |
| `input_option(titel, optionen, value=None)` | Option aus Liste |
| `Form(titel=None, confirm=False, confirm_text="SPEICHERN?")` | Formular erstellen |
| `form.add_text(name, max_length, min_length, default, label, required, password, skip_if, space)` | Textfeld |
| `form.add_number(name, min_value, max_value, max_length, default, label, required, decimal, skip_if)` | Zahlenfeld |
| `form.add_pin(name, length=4)` | PIN-Feld |
| `form.add_option(name, optionen, default)` | Auswahlfeld (↑/↓, ← zurück, →/OK weiter) |
| `form.add_yes_no(name, default=True, yes="JA", no="NEIN")` | Ja/Nein-Feld |
| `form.run()` | Formular starten → `dict` oder `None` |
| `form.get_values()` | Ergebnisse |
| `form.set_value(name, wert)` | Wert vorgeben |
| `form.reset()` | Zurücksetzen |

`skip_if=lambda werte: ...` überspringt ein Feld abhängig von vorherigen Eingaben.

---

## 8. Seiten und Navigation

```python
seite = lcdlib.Page("TITEL", draw=None, refresh_ms=0, show_title=True,
                    lines=None, on_open=None, on_close=None, back_on_left=True)
```

| Befehl | Aufgabe |
|---|---|
| `Page(titel, ...)` | Seite erstellen. `draw(lcd)` zeichnet eigenen Inhalt |
| `page.add_text(x, y, text_oder_funktion)` | Fester oder live aktualisierter Text |
| `page.on(taste, funktion)` | Eigene Funktion für eine Taste (`lcdlib.EXIT` schließt) |
| `page.run()` | Seite blockierend anzeigen |
| `open_page(seite)` | Seite/Menü öffnen |
| `back()` | Zurück |
| `next_page()` / `previous_page()` | Nächste / vorherige Seite |
| `set_pages([s1, s2, ...])` | Reihenfolge für next/previous |
| `get_current_page()` | Aktuelle Seite |
| `refresh_page()` | Neu zeichnen |
| `set_home_page(seite)` / `go_home()` | Startseite festlegen / zur Startseite |
| `close_page()` | Aktuelle Seite schließen |
| `start(startseite)` | Programm dauerhaft ausführen |
| `run(ansicht)` | Beliebige Ansicht ausführen, Ergebnis zurückgeben |
| `run(funktion, globals())` | Programm mit **Fehler-Hilfe** starten (siehe Abschnitt 15) |
| `history()` | Zuletzt geöffnete Ansichten |
| `Screen` | Basisklasse für eigene Ansichten (`draw`, `handle`, `tick`, `close`) |

---

## 9. UI-Elemente

| Befehl | Aufgabe |
|---|---|
| `message(text, seconds=2, title=None)` | Nachricht (verschwindet automatisch; `None` = bis Tastendruck) |
| `alert(text, title="WARNUNG", seconds=None)` | Warnung |
| `error(text, title="FEHLER", seconds=None)` | Fehlermeldung |
| `confirm(frage, yes="JA", no="NEIN", default=True, center=False)` | Ja/Nein → `True`/`False`. `no=None`: nur ein Knopf. `center=True`: Frage zentriert |
| `info(text, button="WEITER", center=False)` | Infoseite mit nur **einem** Knopf zum Fortfahren (z. B. `lcdlib.info("Bist du bereit zum Starten?", button="JA")`). Langer Text bricht um, auf kleinen LCDs mit ↑/↓ blättern. `center=True`: Text und Knopf zentriert, z. B. `lcdlib.info("Deine Zeit:\n{} ms".format(zeit), center=True)`. Gibt `True` zurück |
| `toggle(titel, value=False, on="AN", off="AUS")` | Ein/Aus |
| `selector(titel, optionen, value=None)` | Auswahl mit ←/→ |
| `counter(titel, value, min_value, max_value, step=1, unit="", big_step=None, decimals=None)` | Zähler (↑↓ ±step, ←→ ±10×step) |
| `progress(wert, max_value=100, label=None, row=None, style="bar")` | Fortschrittsbalken (`style="text"`: `[####--] 80%`) |
| `Progress(label, max_value)` → `.update(wert)`, `.step()` | Fortschritt für längere Abläufe |
| `loading(text, seconds)` | Ladeanimation (blockierend) |
| `Loading(text)` → `.update()`, `.done()` | Ladeanimation (nicht blockierend) |
| `status(werte, title=None)` | Mehrere Werte anzeigen |
| `value(label, wert, row=0, unit="", decimals=None)` | Eine Wertzeile |
| `temperature(t, x, y, unit="C", decimals=1)` | Temperatur mit °-Zeichen |
| `battery(prozent, x=None, y=0, show_percent=False)` | Batteriesymbol |
| `icon(name, x, y)` | Eingebautes Symbol |
| `Timer(countdown_s=None)` → `.start() .stop() .reset() .text() .draw(x, y)` | Stoppuhr / Countdown |
| `clock(x, y, seconds=True, date=False)` | Uhrzeit anzeigen |
| `ScrollText(text, row)` → `.update()` | Lauftext (nicht blockierend) |
| `scroll_text(text, row, loops=1)` | Lauftext (blockierend) |
| `credits(zeilen, speed=0.7, center=True, loops=1, skip=True)` | **Abspann:** Text läuft von unten nach oben durch. `zeilen` = Liste oder Text (`\n` = neue Zeile, lange Zeilen werden umgebrochen), `speed` = Sekunden pro Zeile, Taste bricht ab (gibt dann den Tastennamen zurück) |

---

## 10. WLAN-Übertragung – `import lcdlib.transfer as transfer`

| Befehl | Aufgabe |
|---|---|
| `transfer.connect(ssid, passwort, timeout_s=15)` | WLAN verbinden (Anzeige am LCD), gibt IP zurück |
| `transfer.is_connected()` / `transfer.ip()` / `transfer.disconnect()` | WLAN-Status |
| `transfer.sync_time(utc_offset_h=1)` | Uhrzeit per NTP |
| `transfer.configure(ip, port=5000, device="ESP32")` | Standardziel |
| `transfer.send(ip=None, port=None, data=None, **werte)` | Datensatz senden → `True`/`False` |
| `transfer.auto(intervall_s, daten_funktion)` → `.update()` | Automatisch senden |
| `transfer.send_on_button("ok", daten_funktion)` | Per Knopfdruck senden |
| `transfer.get_last_error()` | Letzter Fehlertext |

Am PC: `python pc/receiver.py` (siehe README).

---

## 11. SD-Karte – `from lcdlib import sd`

| Befehl | Aufgabe |
|---|---|
| `sd.init(sck=18, miso=19, mosi=23, cs=5, mount="/sd", freq=None)` | Karte starten |
| `sd.init(folder="/daten")` | Ordner im Flash statt Karte verwenden |
| `sd.deinit()` | Aushängen |
| `sd.exists(datei)` / `sd.is_dir(name)` / `sd.size(datei)` | Prüfen |
| `sd.create(datei)` | Leere Datei |
| `sd.write(datei, daten)` | Schreiben (überschreibt) |
| `sd.append(datei, daten, newline=False)` | Anhängen |
| `sd.read(datei, size=None, offset=0)` | Lesen |
| `sd.read_lines(datei, start=0, count=None)` | Zeilen einzeln (spart RAM) |
| `sd.tail(datei, n)` / `sd.count_lines(datei)` | Letzte Zeilen / Zeilenzahl |
| `sd.copy(quelle, ziel)` | Kopieren |
| `sd.delete(datei)` / `sd.rename(alt, neu)` | Löschen / Umbenennen |
| `sd.listdir(folder="", details=False)` | Inhalt auflisten |
| `sd.mkdir(ordner)` / `sd.rmdir(ordner, recursive=False)` | Ordner |
| `sd.info()` / `sd.format_size(bytes)` | Speicherplatz |
| `sd.format()` | Formatieren (doppelte Sicherheitsabfrage am LCD, oder `confirm="JA"`) |
| `sd.CSVFile(datei, spalten)` → `.add(dict)`, `.rows()`, `.last(n)` | CSV für Excel |
| `sd.log(datei, dict)` | Messwerte mit Datum/Uhrzeit anhängen |
| `sd.choose_file(folder="", ending=None)` | Datei per Menü wählen |
| `sd.show_file(datei)` | Datei am LCD anzeigen |
| `sd.show_info()` | Speicherplatz am LCD |
| `sd.input_filename(titel)` | Dateiname mit der Tastatur eingeben |

### Listen – dauerhaft speichern und an Excel senden

Werte sammeln, die auch nach dem Ausschalten erhalten bleiben. Ohne `sd.init()`
im Flash des ESP32, mit `sd.init(...)` auf der SD-Karte (Ordner `listen`).

```python
import lcdlib
from lcdlib import transfer

zeiten = lcdlib.Liste("Reaktionszeit")    # gibt es die Liste schon, geht sie weiter
zeiten.add(253)                           # wird sofort gespeichert

transfer.connect("MeinWLAN", "MeinPasswort")
transfer.configure(ip="192.168.178.50", port=5000)
lcdlib.send_lists()                       # alle Listen an Excel
```

| Befehl | Aufgabe |
|---|---|
| `lcdlib.Liste(name)` | Liste öffnen bzw. neu anlegen |
| `liste.add(wert)` | Wert hinten anhängen und speichern (auch `add([1, 2, 3])`) |
| `liste.values()` | Alle Werte als normale Python-Liste |
| `len(liste)` / `liste[0]` / `liste[-1]` | Anzahl / erster / letzter Wert |
| `liste.last(n)` | Die letzten `n` Werte |
| `liste.min()` / `liste.max()` / `liste.average()` / `liste.sum()` | Kleinster / größter Wert / Durchschnitt / Summe |
| `for wert in liste:` | Alle Werte durchgehen (spart Speicher) |
| `liste.clear()` / `liste.delete()` | Alle Werte löschen / Liste ganz löschen |
| `lcdlib.list_names()` | Namen aller gespeicherten Listen |
| `lcdlib.send_lists()` | **Alle** Listen per WLAN an den PC senden → `True`/`False`, Anzeige am LCD |
| `lcdlib.send_lists(lists=[zeiten, "Training"])` | Nur bestimmte Listen senden |

Am PC landen die Listen in **`listen.csv`** (neben `messdaten.csv`): **jede
Liste ist eine Spalte**, der Name steht oben, die Werte darunter. Die Datei
wird bei jedem Senden neu geschrieben und enthält immer alle gesendeten Listen.

| Reaktionszeit | Training |
|---|---|
| 123 | 312 |
| 7478 | 287 |
| 734 | |

---

## 12. Umstieg von anderen Bibliotheken – `from lcdlib.compat import …`

| Klasse | Wie | Beispiel |
|---|---|---|
| `Character_LCD_I2C(i2c, spalten, zeilen, address=0x27)` | Adafruit CircuitPython | `lcd.message = "Hallo\nWelt"`, `lcd.cursor_position(x, y)` |
| `I2cLcd(i2c, adresse, zeilen, spalten)` | python_lcd (MicroPython) | `lcd.putstr("Hallo\nWelt")`, `lcd.move_to(x, y)` |
| `LiquidCrystal_I2C(adresse, spalten, zeilen, sda=21, scl=22)` | Arduino | `lcd.init()`, `lcd.setCursor(0, 0)`, `lcd.print("Hallo")` |
| `CharLCD("PCF8574", adresse, cols=20, rows=4)` | RPLCD (Raspberry Pi) | `lcd.cursor_pos = (zeile, spalte)`, `lcd.write_string("Hallo")` |

Alle Befehle und Übersetzungstabellen: [VERGLEICH.md](VERGLEICH.md).
Danach funktionieren zusätzlich alle lcdlib-Befehle.

---

## 13. Ton – `from lcdlib import sound` und `piezo`

Verkabelung: [HARDWARE.md → Ton](HARDWARE.md#ton-lautsprecher). Beispiele: `examples/einfach/ton/` (7 ganz kleine Programme nur mit `tone`/`noTone`), `examples/einfach/19_ton_ohne_lcd.py`, `examples/schwer/16_ton.py`.

**Kein LCD nötig:** Für Ton (und Tasten, Listen, Uhr) muss kein LCD
angeschlossen sein – `lcdlib.init(...)` einfach weglassen. Soll dasselbe
Programm mit und ohne LCD laufen: `lcdlib.init(..., required=False)`.

**Ganz einfach (wie Arduino)** – Piezo oder Lautsprecher über Transistor/PAM8403,
kein `sound.init()` nötig, der Pin steht im Befehl:

```python
from lcdlib import tone, noTone

LAUTSPRECHER = 4                  # Pin festlegen

tone(LAUTSPRECHER, 440)           # Dauerton 440 Hz
noTone(LAUTSPRECHER)              # Ton aus
tone(LAUTSPRECHER, 1000, 200)     # 1000 Hz für 200 ms
```

| Befehl | Aufgabe |
|---|---|
| `tone(pin, frequenz)` | Dauerton mit der Frequenz in Hz, bis `noTone(pin)` |
| `tone(pin, frequenz, dauer)` | Ton für `dauer` Millisekunden. Das Programm wartet so lange, danach ist der Ton aus |
| `noTone(pin)` | Ton am Pin sofort aus (auch `no_tone(pin)` oder `sound.noTone()`) |

### Piezo ohne Verzögerung – `from lcdlib import piezo`

Für **Piezo-Summer**, wenn der Ton **sofort** da sein muss (Reaktionstest,
Startsignal). Ein Lautsprecher mit Verstärker puffert den Ton kurz vorher –
der Piezo hängt direkt am Pin, `piezo.an()` schaltet ihn ohne jedes Warten ein.
Kein `init` und kein LCD nötig. Anschluss: Piezo **+** an den Pin, **−** an GND.

```python
from lcdlib import piezo

PIEZO = 4

piezo.an(PIEZO)            # Ton an – sofort
piezo.aus(PIEZO)           # Ton aus
piezo.piep(PIEZO)          # kurzer Piep (100 ms)
piezo.ton(PIEZO, 440, 500) # 440 Hz, 500 ms lang
```

| Befehl | Aufgabe |
|---|---|
| `piezo.an(pin)` / `piezo.an(pin, hz)` | Ton an (Standard 2000 Hz, da sind Piezos am lautesten). Kehrt sofort zurück |
| `piezo.aus(pin)` / `piezo.aus()` | Ton aus / alle Piezos aus |
| `piezo.piep(pin, ms=100, hz=2000)` | Kurzer Piep (wartet) |
| `piezo.ton(pin, hz, ms)` | Ton mit Länge (wartet). Ohne `ms`: Dauerton |
| `piezo.alarm(pin, mal=3)` | Mehrmals schnell piepen |
| `piezo.melodie(pin, "C4 E4 G4 C5:2")` | Melodie (Notenschrift wie unten) oder Liste `[(Hz, ms), ...]` |
| `piezo.pause(ms)` | Warten |
| `piezo.lautstaerke(0..10)` | Lautstärke (ohne Zahl: abfragen) |
| `piezo.bereit(pin)` | Optional: Pin vorher vorbereiten – dann ist auch der allererste Ton sofort da |
| `piezo.aktiv(pin)` | Für einen **aktiven** Summer (piept von selbst): danach nur an/aus |
| `piezo.ist_an(pin)` | Läuft gerade ein Ton? |
| `piezo.ende()` | Alles aus, Pins freigeben |

Englische Namen gehen auch: `on`, `off`, `beep`, `tone`, `melody`, `volume`.

**Welches nehmen?**

| | `piezo` | `tone()` / `sound` |
|---|---|---|
| Ton kommt | sofort | Piezo: sofort · I2S-Verstärker: kurz verzögert (Puffer) |
| Melodie im Hintergrund | nein (wartet) | ja |
| WAV-Dateien, guter Klang | nein | ja (mit I2S-Verstärker) |
| Am besten für | Reaktionstest, Signale, Piepen | Musik, Effekte, Menü-Klicks |

**Optional – alle Ton-Befehle:**

| Befehl | Aufgabe |
|---|---|
| `sound.init(pin=4, volume=7)` | Einfacher Lautsprecher (über Transistor/PAM8403) oder Piezo – PWM |
| `sound.init(bclk=14, lrc=13, din=4)` | I2S-Verstärker MAX98357A + normaler Lautsprecher (besserer Klang, WAV) |
| `sound.deinit()` / `sound.is_ready()` / `sound.kind()` | Beenden / gestartet? / `"pwm"` oder `"i2s"` |
| `sound.beep(hz=1000, ms=100)` | Kurzer Piep (wartet) |
| `sound.tone(hz, ms=None, wait=False)` | Ton; ohne `ms` Dauerton bis `stop()` |
| `sound.no_tone()` / `sound.stop()` | Ton/Melodie/WAV sofort aus |
| `sound.play(melodie, tempo=120, wait=False, loop=False)` | Melodie, läuft im Hintergrund weiter |
| `sound.effect(name, wait=False)` | Eingebauter Ton, Namen: `sound.effects()` |
| `sound.play_wav(datei, wait=True)` | WAV-Datei (nur I2S), z. B. `"/sd/ding.wav"` |
| `sound.wav_info(datei)` | `(Abtastrate, Bit, Kanäle, Sekunden)` |
| `sound.is_playing()` / `sound.wait()` | Läuft noch? / Warten bis fertig |
| `sound.volume(0..10)` / `sound.volume()` | Lautstärke setzen / abfragen |
| `sound.mute()` / `sound.mute(False)` / `sound.is_muted()` | Stumm |
| `sound.feedback(on=True, keys=True, errors=True)` | Klick bei Tastendruck, Ton bei Fehlern und Warnungen |
| `sound.update()` | Nur in eigenen Schleifen mit `time.sleep()` nötig |

**Melodien schreiben:** Noten mit Leerzeichen getrennt, nach `:` der Notenwert.

| Schreibweise | Bedeutung |
|---|---|
| `C4 D4 E4` | Note + Oktave (A4 = 440 Hz), Standard: Viertelnote |
| `C5:2` / `C5:8` | Halbe / Achtel (1, 2, 4, 8, 16, 32) |
| `G4:4.` | Punktiert (1,5-fach so lang) |
| `C#4`, `Eb4` | Kreuz und b |
| `H4` = `B4` | deutsches H, englisches B |
| `P:4` oder `-:4` | Pause |
| `440:8` | direkt eine Frequenz in Hz |
| `"Name:d=4,o=5,b=120:8c,8e,8g,2c6"` | RTTTL-Klingelton (wie alte Handys) |

**Eingebaute Töne:** `piep`, `klick`, `taste`, `ok`, `fehler`, `warnung`,
`start`, `fertig`, `aus`, `alarm`.

**Hintergrund:** Melodien und WAV laufen weiter, solange das Programm Menüs,
`lcdlib.update()` oder `lcdlib.sleep_ms()` benutzt. Bei `time.sleep()`
stockt der Ton → besser `lcdlib.sleep_ms()` verwenden.

**WAV-Dateien:** unkomprimiert (PCM), 8 oder 16 Bit, mono oder stereo.
Am besten **16 Bit, 16000 Hz, mono** (z. B. mit Audacity: *Datei → Exportieren
→ WAV, 16-bit PCM*).

---

## 14. Uhrzeitmodul – `from lcdlib import rtc`

Verkabelung: [HARDWARE.md → Uhrzeitmodul](HARDWARE.md#uhrzeitmodul-rtc).
Beispiele: `examples/einfach/18_uhr_einfach.py` (nur die sechs Befehle), `examples/schwer/17_uhr.py` (Anzeige + Stellen mit Tasten).

**Die sechs einfachen Befehle** – mehr braucht man meistens nicht. Das Modul
wird beim ersten Befehl automatisch gesucht.

| Befehl | Aufgabe | Beispiel |
|---|---|---|
| `rtc.seth(stunde)` | Stunde stellen (0–23) | `rtc.seth(14)` |
| `rtc.setm(minute)` | Minute stellen (0–59) | `rtc.setm(30)` |
| `rtc.sets(sekunde)` | Sekunde stellen (0–59) | `rtc.sets(0)` |
| `rtc.geth()` | Stunde lesen | `h = rtc.geth()` |
| `rtc.getm()` | Minute lesen | `m = rtc.getm()` |
| `rtc.gets()` | Sekunde lesen | `s = rtc.gets()` |

```python
from lcdlib import rtc
h = rtc.geth()
m = rtc.getm()
lcdlib.print_at(0, 0, "{:02d}:{:02d}".format(h, m))
if h == 7 and m == 0:
    print("Aufstehen!")
```

**Weitere Befehle (optional):**

| Befehl | Aufgabe |
|---|---|
| `rtc.init()` | Modul suchen (DS3231, DS1307 oder PCF8563) am Bus des LCDs, Systemuhr stellen |
| `rtc.init(sda=…, scl=…, chip="DS3231", summer_time=True, sync=True)` | Mit eigenen Pins / festem Modul; `summer_time=False`: keine Umstellung |
| `rtc.now()` | `(Jahr, Monat, Tag, Stunde, Minute, Sekunde)` |
| `rtc.now_str(seconds=True)` | `"03.12.2026 14:30:05"` |
| `rtc.date_str()` / `rtc.time_str(seconds=True)` | `"03.12.2026"` / `"14:30:05"` |
| `rtc.weekday()` / `rtc.weekday_name(short=False)` | 0 = Montag … 6 = Sonntag / `"Donnerstag"` oder `"DO"` |
| `rtc.set(2026, 12, 3, 14, 30)` | Uhr stellen (Zeit wie auf der Wanduhr) |
| `rtc.set_with_buttons(title="UHR STELLEN")` | Datum und Uhrzeit mit den Tasten stellen |
| `rtc.sync_ntp(utc_offset=1)` | Uhr aus dem Internet stellen (vorher WLAN verbinden) |
| `rtc.lost_power()` | `True`: Zeit ungültig (neues Modul, Knopfzelle leer) |
| `rtc.temperature()` | Temperatur im Modul in °C (nur DS3231) |
| `rtc.is_summer_time()` | Gilt gerade Sommerzeit? |
| `rtc.sync_system()` | Systemuhr des ESP32 nach dem Modul stellen |
| `rtc.chip()` / `rtc.is_ready()` / `rtc.deinit()` | Modulname / gestartet? / beenden |

**Uhr stellen mit den Tasten:** ↑ ↓ ändert den Wert (Halten = schnell nur bei `lcdlib.step_on_release(False)`),
→ oder OK springt zum nächsten Feld, ← zum vorigen. OK beim letzten Feld
(Minute) speichert, ← beim ersten Feld (Tag) bricht ab.

**Sommerzeit:** Das Modul speichert immer die Normalzeit (Winterzeit). Die
Stunde Sommerzeit wird nach der EU-Regel automatisch dazugerechnet
(letzter Sonntag im März bis letzter Sonntag im Oktober).

**Systemuhr:** Nach `rtc.init()` stimmen auch `lcdlib.clock()`, `sd.log()`
und die Datum/Uhrzeit-Spalten in CSV-Dateien. Die Systemuhr wird alle
10 Minuten automatisch nachgestellt (in Menüs, `lcdlib.update()` und
`lcdlib.sleep_ms()`).

---

## 15. OLED – `from lcdlib import oled`

Ein oder zwei OLEDs (SSD1306 / SH1106) für **Text, Emojis und Lauftext**.
Zwei OLEDs nebeneinander sind eine Fläche von 256 × 64 Punkten. Ein Emoji
ohne Position steht genau über der Mitte. Ausführlich mit Verkabelung und
Bild aller Emojis: **[OLED.md](OLED.md)**. Beispiele: `examples/einfach/22_oled_text.py`
bis `24_oled_lauftext.py`, `examples/schwer/25_oled_stimmung.py`.

| Befehl | Aufgabe | Beispiel |
|---|---|---|
| `oled.print(text)` | Text Zeile für Zeile (rutscht nach oben) | `oled.print("Hallo")` |
| `oled.print_line(zeile, text)` | Zeile 0–7 neu schreiben; `align="center"`, `size=2`, `display=1`/`2` | `oled.print_line(0, "Punkte: 7")` |
| `oled.print_at(x, y, text)` | Text an eine Stelle in Punkten (`None` = Mitte) | `oled.print_at(None, 50, "OK")` |
| `oled.emoji(name)` | Emoji groß in der Mitte; `size=32`, `x=`, `y=`, `display=1`/`2` | `oled.emoji("zwinkern")` |
| `oled.scroll_text(text)` | Lauftext über beide OLEDs; `size`, `y`, `loops`, `step` | `oled.scroll_text("Top {herz}")` |
| `oled.clear()` | alles löschen (`display=1`/`2`: nur ein OLED) | `oled.clear()` |
| `oled.emojis()` | alle Emoji-Namen anzeigen | `oled.emojis()` |
| `oled.animation(name)` | Smiley-Animation: `"weinen"`, `"kneifen"`, `"blinzeln"`, `"zwinkern"`, `"lachen"`, `"herz"` … | `oled.animation("weinen")` |
| `oled.animationen()` | alle Animationen anzeigen | `oled.animationen()` |
| `oled.emoji_lauf(name)` | Emoji läuft über beide OLEDs; `richtung="links"`/`"hoch"`/`"runter"` | `oled.emoji_lauf("herz")` |
| `oled.huepfen(name)` / `oled.wackeln(name)` | Emoji hüpft / wackelt | `oled.huepfen("glücklich")` |
| `oled.hin_und_her(text)` | Text prallt hin und her | `oled.hin_und_her("Bereit?")` |
| `oled.scroll_text(text, richtung="hoch")` | Lauftext nach oben (wie ein Abspann) | |
| `oled.blinken()` | ganzes Bild blinkt | `oled.blinken(mal=3)` |

`{name}` im Text wird zum Emoji: `oled.print("Ich {herz} dich")`. Bei `.format()`
doppelte Klammern: `"{{herz}} {} ms".format(zeit)`.

Weitere Befehle (optional): `oled.init(sda2=…, scl2=…, chip="SH1106", swap=True, flip=True, gap=6)`,
`oled.emoji_demo()`, `oled.contrast(0–255)`, `oled.invert()`, `oled.flip()`, `oled.on()`/`oled.off()`,
`oled.pixel`, `oled.line`, `oled.rect`, `oled.circle`, `oled.text_width`, `oled.auto_show(False)` + `oled.show()`,
`oled.info()`, `oled.count()`, `oled.width()`, `oled.height()`.

---

## 16. Fehler-Hilfe – Abstürze auf Deutsch erklärt

Ganz unten im Programm statt `An()`:

```python
lcdlib.run(An, globals())
```

Stürzt das Programm ab, steht unter dem normalen Traceback in der
Kommandozeile (Thonny unten):

```
====================================================
FEHLER-HILFE (lcdlib)
Wo:   Zeile 107, in Reax_Test
Was:  TypeError: function takes 1 positional arguments but 0 were given
Bedeutet: Beim Aufruf einer Funktion stimmt die Anzahl der Werte in den Klammern nicht.
          Sie braucht 1, bekommen hat sie 0.
So behebst du es:
  1. In der genannten Zeile den Aufruf suchen und so viele Werte in die
     Klammern schreiben, wie bei def … in den Klammern stehen.
  ...
====================================================
```

| Befehl | Aufgabe |
|---|---|
| `run(funktion, globals())` | Funktion starten; bei Absturz: Zeile, Bedeutung, Lösung, bei Tippfehlern „Meintest du …?“. Ton geht aus, das LCD zeigt „FEHLER / Zeile …“. Mit STOP beendet = kein Fehler |
| `explain(fehler, globals())` | Dieselbe Erklärung als Text, z. B. `except Exception as e: print(lcdlib.explain(e))` – geht auch mit dem Text einer Meldung |
| `erklaere(fehler)` | Erklärung **ausgeben**: Fehler aus `try/except` oder die eingefügte rote Meldung als Text, z. B. `lcdlib.erklaere("NameError: name 'zeit' isn't defined")` |
| `warum()` | In der Kommandozeile eintippen: erklärt den **letzten** Fehler noch einmal |
| `fehlerhilfe(False)` | Automatische Erklärung in Menüs/Tasten ausschalten (Standard: an) |

- **Auch ohne `run`:** Stürzt eine Funktion ab, die ein Menü, eine Seite oder
  eine Taste (`on_button`) gestartet hat, erklärt lcdlib den Fehler sofort
  automatisch. Darunter zeigt Thonny wie immer die Original-Meldung.
- **Jeder Fehler hat eine Erklärung** – alle Fehlerarten von MicroPython,
  auch `OSError` mit Nummer (z. B. `OSError: 116` = Zeitüberschreitung) und die
  typischen ESP32-Meldungen (Pins, PWM, I²C, WLAN, SD).
- Fehler ganz ohne Menü und ohne `run` (z. B. ein Tippfehler oben im
  Programm): die rote Meldung kopieren und `lcdlib.erklaere("…")` eintippen –
  oder in den KI-Support einfügen.
- Das Hilfe-Modul wird **erst beim Absturz** geladen – es kostet vorher
  keinen RAM.
- Fehler, bei denen das Programm gar nicht erst startet (`SyntaxError`,
  `IndentationError`), kann `run` nicht abfangen. Sie stehen mit Lösung in
  [FEHLER.md](FEHLER.md).
- Alle Fehlermeldungen mit Lösung: [FEHLER.md](FEHLER.md) – oder zum Suchen
  [fehlerliste.html](fehlerliste.html) im Browser öffnen und die Meldung einfügen.
- Jeder Befehl mit allen Parametern (automatisch erzeugt): [API.md](API.md).

