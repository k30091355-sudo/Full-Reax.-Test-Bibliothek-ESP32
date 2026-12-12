# Alle Befehle (automatisch aus dem Quellcode)

> Diese Datei wird erzeugt: `python tools/api_doku.py` – nicht von Hand ändern.
> Erklärungen mit Beispielen stehen in [BEFEHLE.md](BEFEHLE.md).

Hier steht **jeder** Befehl mit **genau** den Parametern, die es gibt.
`name=Wert` heißt: darf man weglassen, dann gilt dieser Wert.

## lcdlib – Allgemein

### lcdlib.LCDError(message)

Fehler der LCD-Bibliothek mit verständlichem deutschen Text.

### lcdlib.set_error_mode(mode)

Fehlermodus festlegen: "print" oder "raise".

### lcdlib.Screen()

Basisklasse. Eigene Ansichten überschreiben draw() und handle().

Benutzung: `ansicht = lcdlib.Screen(…)`, dann:

- `ansicht.close(result=None)`
- `ansicht.on(button, func)` – Eigene Funktion für eine Taste festlegen (überschreibt Standard). Die Funktion bekommt keine Argumente.
- `ansicht.refresh()`

## lcdlib – Initialisierung

### lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22, i2c=None, required=True, **einstellungen)

LCD starten.

### lcdlib.add_lcd(cols=16, rows=2, address=None, sda=None, scl=None, **einstellungen)

Ein WEITERES LCD anmelden (das erste kommt mit init()).

### lcdlib.use(lcd)

Ab jetzt gehen lcdlib-Befehle, Menüs, Tastaturen und Meldungen auf dieses LCD. Gibt das bisher aktive LCD zurück (zum Zurückschalten). Statt des LCD-Objekts geht auch die Nummer: use(1) = erstes LCD.

### lcdlib.get_lcds()

Liste aller LCDs (erstes = init(), dann add_lcd() in Reihenfolge).

### lcdlib.deinit(clear=True, backlight_off=False)

Verbindung zu allen LCDs beenden.

### lcdlib.config(**einstellungen)

Einstellungen zur Laufzeit ändern, z. B. config(overflow="wrap").

### lcdlib.lcd()

Das LCD-Objekt (für objektorientierte Nutzung).

### lcdlib.scan_i2c(sda=21, scl=22, freq=100000, show=True)

I²C-Geräte suchen und anzeigen.

### lcdlib.get_address()

I²C-Adresse des LCDs

### lcdlib.get_size()

(spalten, zeilen)

### lcdlib.width()

Spalten / Zeilen

### lcdlib.height()

Spalten / Zeilen

## lcdlib – Tasten

### lcdlib.buttons(up=None, down=None, left=None, right=None, ok=None, pull="up", active_low=None, debounce=None, **einstellungen)

lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27) lcdlib.buttons.update() (Tasten einlesen)

- `lcdlib.buttons.add(name, pin, pull="up", active_low=None)`
- `lcdlib.buttons.clear()`
- `lcdlib.buttons.manager()`
- `lcdlib.buttons.update()` – Tasten einlesen (macht die Bibliothek normalerweise selbst)

### lcdlib.set_debounce(ms)

Entprellzeit in Millisekunden (Standard 30).

### lcdlib.set_repeat(delay_ms=None, rate_ms=None, enabled=True, hold_ms=None)

Tastenwiederholung: Verzögerung bis zur ersten Wiederholung und Abstand zwischen Wiederholungen (ms).

### lcdlib.step_on_release(on=True)

True (Standard): Menüs, Tastaturen usw. gehen erst beim Loslassen einer Taste weiter; Halten scrollt nicht. False: schon beim Drücken, mit automatischer Wiederholung beim Halten (siehe set_repeat).

### lcdlib.button_pressed(name)

True, wenn seit der letzten Abfrage gedrückt (bei step_on_release(True) erst nach dem Loslassen). Jeder Druck zählt nur einmal: Was ein Menü schon benutzt hat, meldet button_pressed() nicht noch einmal – und umgekehrt

### lcdlib.button_released(name)

True, wenn losgelassen

### lcdlib.button_held(name, ms=None)

True, solange gedrückt (optional mindestens ms)

### lcdlib.button_repeat(name)

True beim Drücken und bei jeder Wiederholung (Wiederholung nur bei step_on_release(False))

### lcdlib.get_button()

Zuletzt gedrückte Taste ("up", "down", "left", "right", "ok") oder None.

### lcdlib.wait_button(names=None, timeout_ms=None)

Auf einen Tastendruck warten. Gibt den Tastennamen zurück.

### lcdlib.wait_ok(timeout_ms=None)

Auf OK warten

### lcdlib.press(name, kind=PRESS)

Tastendruck simulieren (z. B. Fernsteuerung über REPL).

### lcdlib.on_button(name, func)

Globale Funktion für eine Taste (wenn keine Ansicht sie benutzt). Wird in lcdlib.update() bzw. in laufenden Menüs ausgeführt.

### lcdlib.update()

Ein Durchlauf ohne Warten: Tasten lesen, Ereignisse ausführen, Anzeige aktualisieren. Für eigene Hauptschleifen.

### lcdlib.set_idle(seconds, action="backlight", on_wake=None)

Energiesparen: nach 'seconds' ohne Tastendruck Licht aus. action: "backlight" (Licht aus), "display" (Display + Licht aus) oder eine eigene Funktion. on_wake: Funktion beim Aufwachen. Der erste Tastendruck weckt nur auf. set_idle(0) schaltet es ab. Wirkt in Menüs/Seiten und in eigenen Schleifen mit lcdlib.update().

### lcdlib.is_sleeping()

Energiesparmodus abfragen / sofort aufwecken

### lcdlib.wake()

Energiesparmodus abfragen / sofort aufwecken

## lcdlib – LCD-Befehle

### lcdlib.clear()

Display löschen, Cursor auf (0, 0)

### lcdlib.home()

Cursor auf (0, 0)

### lcdlib.print(*werte, sep=" ")

Text an der Cursorposition schreiben (wie print)

### lcdlib.print_at(x, y, *werte, sep=" ")

Text ab Spalte x in Zeile y

### lcdlib.print_number(value, decimals=None, x=None, y=None, width=None, align="right")

Zahl ausgeben

### lcdlib.print_line(y, text="", align="left")

Ganze Zeile schreiben (Rest wird gelöscht)

### lcdlib.print_center(y, text)

Zeile zentriert / rechtsbündig

### lcdlib.print_right(y, text)

Zeile zentriert / rechtsbündig

### lcdlib.print_wrap(text, y=0)

Text wortweise auf mehrere Zeilen verteilen

### lcdlib.clear_line(y)

Zeile / Bereich löschen

### lcdlib.clear_area(x, y, width)

Zeile / Bereich löschen

### lcdlib.set_cursor(x, y)

Cursor setzen / abfragen

### lcdlib.get_cursor()

Cursor setzen / abfragen

### lcdlib.cursor_on()

Hardwarecursor (Unterstrich) ein/aus

### lcdlib.cursor_off()

Hardwarecursor (Unterstrich) ein/aus

### lcdlib.cursor_blink(on=True)

Blinkender Blockcursor

### lcdlib.display_on()

Anzeige ein/aus (Inhalt bleibt)

### lcdlib.display_off()

Anzeige ein/aus (Inhalt bleibt)

### lcdlib.backlight_on()

Beleuchtung

### lcdlib.backlight_off()

Beleuchtung

### lcdlib.backlight(on=None)

Beleuchtung

### lcdlib.scroll_left(steps=1)

Gesamten Inhalt verschieben

### lcdlib.scroll_right(steps=1)

Gesamten Inhalt verschieben

### lcdlib.autoscroll(on=True)

HD44780-Autoscroll

### lcdlib.left_to_right()

Schreibrichtung

### lcdlib.right_to_left()

Schreibrichtung

### lcdlib.create_char(slot, glyph)

Eigenes Zeichen in Platz 0..7 (8 Zeilen à 5 Bit)

### lcdlib.free_char(slot)

Reservierten Platz freigeben

### lcdlib.write_char(code, x=None, y=None)

Zeichen per Code ausgeben (0..7 eigene Zeichen)

### lcdlib.define_glyph(name, glyph)

Benanntes eigenes Zeichen (Platz wird automatisch vergeben)

### lcdlib.write_glyph(name, x=None, y=None)

Benanntes/eingebautes Zeichen ausgeben

### lcdlib.glyph_names()

Liste eingebauter Symbole

### lcdlib.set_charset(mode="GERMAN", rom=None)

Zeichensatz wechseln

### lcdlib.map_char(ch, target)

Eigene Zuordnung: ROM-Code oder Glyphenname, z. B. nach define_glyph("euro", ...): map_char("€", "euro")

### lcdlib.command(cmd)

Direktes HD44780-Kommando (Low-Level)

### lcdlib.write(data)

Direkte Datenübertragung (Zeichencodes)

### lcdlib.redraw()

Display komplett neu übertragen

### lcdlib.flush()

Gesammelte Änderungen sofort senden

### lcdlib.hold()

Ausgaben sammeln; mit release() gemeinsam übertragen.

### lcdlib.release()

Ausgaben sammeln und gemeinsam senden

### lcdlib.reinit()

Controller neu starten (z. B. nach Wackelkontakt), Inhalt wiederherstellen

## lcdlib – Menüs & Co.

### lcdlib.Menu(title="", items=None, mode="scroll", show_title=None, cursor="arrow", wrap=True, back_item="Zurück", align="left", refresh_ms=0, scroll_marks=True, exit_on_left=False, **einstellungen)

Neues Menü. Mit titel gibt es eine Überschrift, ohne (Menu()) sind alle Zeilen Menüpunkte

Benutzung: `menu = lcdlib.Menu(…)`, dann:

- `menu.add(name, target=None, symbol=None, status=None, enabled=True, stay=False, value=None, at=None)` – Menüpunkt hinzufügen. target: Funktion, Untermenü (Menu), Seite (Page) oder None (None = run() gibt den Namen/Wert zurück).
- `menu.add_list(name, options, value=None, on_change=None, wrap=True)` – Auswahlliste im Menü: ←/→ (oder OK) blättert durch options. value: Startwert (Element von options) oder None = erstes.
- `menu.add_range(name, value=0, min_value=None, max_value=None, step=1, unit="", on_change=None, decimals=None, wrap=False)` – Zahl im Menü: ←/→ ändert um step (Halten = schnell), OK öffnet den großen Zähler-Dialog.
- `menu.add_toggle(name, value=False, on_change=None, on="AN", off="AUS")` – Schalter im Menü: OK, ← oder → wechselt AN/AUS. menu.get_value(name) liefert True/False.
- `menu.back()` – Menü schließen und zum vorherigen zurückkehren.
- `menu.clear()` – Menü leeren
- `menu.close(result=None)` – Menü schließen
- `menu.disable(key)` – (De)aktivieren – deaktivierte werden übersprungen
- `menu.enable(key, on=True)` – Menüpunkt aktivieren/deaktivieren (deaktivierte werden übersprungen).
- `menu.get(key)`
- `menu.get_selected()` – Ausgewählter Eintrag
- `menu.get_value(key)` – Aktueller Inline-Wert (Schalter/Liste/Zahl) eines Menüpunkts.
- `menu.on(button, func)` – Eigene Funktion für eine Taste festlegen (überschreibt Standard). Die Funktion bekommt keine Argumente.
- `menu.on_event(event, func)` – Ereignis: "select", "enter", "back", "change", "page_change".
- `menu.open()` – Menü öffnen ohne zu warten (innerhalb eines laufenden Programms).
- `menu.page()`
- `menu.pages()`
- `menu.refresh()` – Neu zeichnen
- `menu.remove(key)` – Menüpunkt (Name oder Nummer) entfernen.
- `menu.rename(key, new_name)` – Umbenennen
- `menu.run()` – Menü anzeigen und bedienen. Kehrt zurück, wenn das Menü geschlossen wird; gibt den Wert des gewählten Eintrags zurück, wenn dieser keine Funktion hat.
- `menu.select()` – Ausgewählten Menüpunkt ausführen.
- `menu.set_cursor(key)` – Auswahl auf einen Menüpunkt setzen (Name oder Nummer).
- `menu.set_mode(mode)` – "scroll" (Liste scrollt) oder "page" (Seiten mit ←/→).
- `menu.set_show_title(on)` – Überschrift zeigen (True), weglassen (False) oder automatisch (None: an, wenn ein Titel angegeben ist). Ohne Überschrift zeigt schon die erste Zeile Menüpunkte.
- `menu.set_status(key, status)` – Status rechts (Text, True/False = AN/AUS, oder Funktion)
- `menu.set_symbol(key, symbol)` – Symbol vor dem Namen
- `menu.set_title(title)` – Titel ändern
- `menu.set_value(key, value)` – Wert eines Schalters/einer Liste/Zahl lesen/setzen
- `menu.values()` – Alle Inline-Werte als Liste von (Name, Wert).

### lcdlib.Keyboard(title="TEXT", value="", max_length=None, min_length=0, allow_empty=True, space=True, delete=True, password=False, cursor="invert", wrap=True, layout=None, back=True)

Buchstabentastatur: A-Z, Ä Ö Ü ß, -, Leerzeichen, Löschen, <-- -->.

Benutzung: `kb = lcdlib.Keyboard(…)`, dann:

- `kb.add_char(key)`
- `kb.close(result=None)`
- `kb.flash(text, ms=1200)` – Kurze Meldung im Eingabefeld anzeigen.
- `kb.get_value()`
- `kb.on(button, func)` – Eigene Funktion für eine Taste festlegen (überschreibt Standard). Die Funktion bekommt keine Argumente.
- `kb.refresh()` – Neu zeichnen
- `kb.result_value()`
- `kb.run()` – Tastatur anzeigen. Gibt ("next", wert) oder ("prev", wert) zurück.
- `kb.set_back(on=True)` – <-- Taste ein-/ausblenden.
- `kb.set_cursor(key)` – Startauswahl: Zeichen (z. B. "A"), "delete", "space", "prev", "next" oder (zeile, spalte).
- `kb.set_delete(on=True)` – Löschtaste ein/aus
- `kb.set_layout(rows)` – Eigenes Raster festlegen (Liste von Textzeilen, siehe Doku). None = Standardlayout.
- `kb.set_max_length(n)` – Maximale Länge
- `kb.set_space(on=True)` – Leertaste ein/aus
- `kb.set_value(value)` – Anfangstext / Text abfragen
- `kb.validate()`

### lcdlib.NumberKeyboard(title="ZAHL", value=None, min_value=None, max_value=None, max_length=None, decimal=False, allow_empty=False, as_string=False, password=False, cursor="invert", wrap=True, layout=None, delete=True, min_length=0, back=True)

Zahlentastatur mit eigenem Raster: 0-9, Löschen, optional - und .

Benutzung: `kb = lcdlib.NumberKeyboard(…)`, dann:

- `kb.add_char(key)`
- `kb.close(result=None)`
- `kb.digits()`
- `kb.flash(text, ms=1200)` – Kurze Meldung im Eingabefeld anzeigen.
- `kb.get_value()`
- `kb.number()` – Aktuellen Wert als Zahl (oder None).
- `kb.on(button, func)` – Eigene Funktion für eine Taste festlegen (überschreibt Standard). Die Funktion bekommt keine Argumente.
- `kb.refresh()`
- `kb.result_value()`
- `kb.run()` – Tastatur anzeigen. Gibt ("next", wert) oder ("prev", wert) zurück.
- `kb.set_back(on=True)` – <-- Taste ein-/ausblenden.
- `kb.set_cursor(key)` – Startauswahl: Zeichen (z. B. "A"), "delete", "space", "prev", "next" oder (zeile, spalte).
- `kb.set_delete(on=True)`
- `kb.set_layout(rows)` – Eigenes Raster festlegen (Liste von Textzeilen, siehe Doku). None = Standardlayout.
- `kb.set_max(v)`
- `kb.set_max_length(n)`
- `kb.set_min(v)`
- `kb.set_value(value)`
- `kb.validate()`

### lcdlib.Form(title=None, confirm=False, confirm_text="SPEICHERN?")

Formular erstellen

Benutzung: `form = lcdlib.Form(…)`, dann:

- `form.add_number(name, min_value=None, max_value=None, max_length=None, default=None, label=None, required=True, decimal=False, skip_if=None)` – Zahlenfeld (Zahlentastatur).
- `form.add_option(name, options, default=None, label=None, skip_if=None)` – Auswahlfeld (eine Option aus einer Liste).
- `form.add_pin(name, length=4, label=None, skip_if=None)` – PIN-Feld: nur Ziffern, verdeckt, als Text (führende Nullen bleiben).
- `form.add_text(name, max_length=None, min_length=0, default="", label=None, required=True, password=False, skip_if=None, space=True)` – Textfeld (Buchstabentastatur).
- `form.add_yes_no(name, default=True, label=None, yes="JA", no="NEIN", skip_if=None)` – Ja/Nein-Feld. Ergebnis True/False.
- `form.get_values()` – Ergebnisse
- `form.reset()` – Alle eingegebenen Werte löschen.
- `form.run()` – Formular ausführen. Gibt ein Dictionary mit allen Werten zurück. Der erste Schritt hat kein <--, darum gibt es keinen Abbruch.
- `form.set_value(name, value)` – Wert vorgeben

### lcdlib.Page(title="", draw=None, refresh_ms=0, show_title=True, lines=None, on_open=None, on_close=None, back_on_left=True)

Seite erstellen. draw(lcd) zeichnet eigenen Inhalt

Benutzung: `page = lcdlib.Page(…)`, dann:

- `page.add_text(x, y, text)` – Feste oder veränderliche Anzeige hinzufügen. text kann ein Text oder eine Funktion sein (wird bei jedem Zeichnen aufgerufen, z. B. lambda: "TEMP: {}".format(t)).
- `page.clear_texts()`
- `page.close(result=None)`
- `page.on(button, func)` – Eigene Funktion für eine Taste festlegen (überschreibt Standard). Die Funktion bekommt keine Argumente.
- `page.refresh()`
- `page.run()` – Seite blockierend anzeigen
- `page.set_title(title)`

### lcdlib.run(screen, names=None)

Zwei Verwendungen: lcdlib.run(ansicht) Ansicht (Screen) blockierend ausführen, gibt ihr Ergebnis zurück. lcdlib.run(An, globals()) Funktion starten (ganz unten im Programm statt An()). Stürzt das Programm ab, steht in der Kommandozeile, was man ändern muss (Zeile, Bedeutung, Lösung, „Meintest du …?“).

## lcdlib – Eingaben

### lcdlib.input_text(title="TEXT", max_length=None, value="", min_length=0, allow_empty=True, space=True, password=False, back=False)

Text mit der Buchstabentastatur eingeben. Rückgabe: Text. Es gibt keinen Bildschirm davor, darum hat die Tastatur kein <--. back=True: <-- anzeigen, dann Rückgabe None bei <-- (z. B. Abbrechen). Mehrere Eingaben mit <-- dazwischen: lcdlib.Form.

### lcdlib.input_password(title="PASSWORT", max_length=None, min_length=1, back=False)

Verdeckte Eingabe

### lcdlib.input_number(title="ZAHL", min_value=None, max_value=None, max_length=None, value=None, decimal=False, allow_empty=False, back=False)

Zahl mit der Zahlentastatur eingeben. Rückgabe: int (bzw. float bei decimal=True). Kein <-- (kein Bildschirm davor); back=True: <-- anzeigen, dann Rückgabe None bei <--.

### lcdlib.input_pin(title="PIN", length=4, back=False)

PIN eingeben (verdeckt). Rückgabe als Text, z. B. "0815".

### lcdlib.input_yes_no(question, default=True)

Ja/Nein-Frage. Gibt True (ja) oder False (nein) zurück. no=None: nur eine Taste (wie info()). center=True: Frage zentriert.

### lcdlib.input_option(title, options, value=None)

Eine Option aus einer Liste wählen (Menüliste). Gibt die Option zurück.

## lcdlib – Seiten

### lcdlib.open_page(screen)

Seite/Menü öffnen

### lcdlib.back()

Zurück

### lcdlib.next_page()

Nächste / vorherige Seite

### lcdlib.previous_page()

Nächste / vorherige Seite

### lcdlib.get_current_page()

Aktuelle Seite

### lcdlib.refresh_page()

Neu zeichnen

### lcdlib.set_home_page(screen)

Startseite festlegen / zur Startseite

### lcdlib.set_pages(page_list)

Reihenfolge für next/previous

### lcdlib.go_home()

Startseite festlegen / zur Startseite

### lcdlib.close_page()

Aktuelle Seite schließen

### lcdlib.start(home=None)

Programm dauerhaft mit Startseite/Hauptmenü ausführen.

### lcdlib.history()

Liste der zuletzt geöffneten Ansichten (Titel).

## lcdlib – UI-Elemente

### lcdlib.message(text, seconds=2.0, title=None)

Nachricht (verschwindet automatisch; None = bis Tastendruck)

### lcdlib.alert(text, title="WARNUNG", seconds=None)

Warnung

### lcdlib.error(text, title="FEHLER", seconds=None)

Fehlermeldung

### lcdlib.confirm(question, yes="JA", no="NEIN", default=True, center=False)

Ja/Nein → True/False. no=None: nur ein Knopf. center=True: Frage zentriert

### lcdlib.info(text, button="WEITER", center=False)

Seite mit Text und nur einer Taste (z. B. „→ WEITER“ oder „→ JA“). Wartet auf OK. Langer Text wird umgebrochen. center=True: zentriert.

## lcdlib – Listen

### lcdlib.Liste(name)

Liste, die dauerhaft gespeichert wird (Flash oder SD-Karte). Gibt es sie schon, werden die gespeicherten Werte weiterbenutzt.

Benutzung: `liste = lcdlib.Liste(…)`, dann:

- `liste.add(value)` – Wert hinten anhängen und sofort speichern.
- `liste.average()` – Durchschnitt (None, wenn leer).
- `liste.clear()` – Alle Werte löschen (die Liste selbst bleibt).
- `liste.count()` – Anzahl der Werte.
- `liste.delete()` – Liste samt Datei löschen.
- `liste.last(n=1)` – Die letzten n Werte als Liste.
- `liste.max()` – Kleinster / größter Wert / Durchschnitt / Summe
- `liste.min()` – Kleinster / größter Wert / Durchschnitt / Summe
- `liste.sum()` – Kleinster / größter Wert / Durchschnitt / Summe
- `liste.values()` – Alle Werte als normale Python-Liste.

### lcdlib.list_names()

Namen aller gespeicherten Listen.

### lcdlib.send_lists(ip=None, port=None, lists=None, show=True)

Alle Listen (oder lists=[...]) per WLAN an den PC senden. In Excel (listen.csv) wird jede Liste eine Spalte. Vorher WLAN mit transfer.connect(...) verbinden. Gibt True/False zurück.

## lcdlib – Ton (wie Arduino)

### lcdlib.tone(pin, frequency, duration=None)

Ton am Pin (Piezo oder Lautsprecher über Transistor/Verstärker). frequency in Hz. Ohne duration: Dauerton bis noTone(pin). Mit duration (ms): spielt so lange und macht dann weiter.

### lcdlib.noTone(pin=None)

Ton am Pin sofort aus (pin darf auch fehlen).

### lcdlib.toggle(title, value=False, on="AN", off="AUS")

Ein/Aus

### lcdlib.selector(title, options, value=None)

Auswahl mit ←/→

### lcdlib.counter(title, value=0, min_value=None, max_value=None, step=1, unit="", big_step=None, decimals=None)

Zähler (↑↓ ±step, ←→ ±10×step)

### lcdlib.progress(value, max_value=100, label=None, row=None, style="bar", show_percent=True)

Fortschrittsbalken (style="text": [####--] 80%)

### lcdlib.Progress(label=None, max_value=100, style="bar", row=None)

Fortschritt für längere Abläufe

### lcdlib.loading(text="LADEN", seconds=2.0)

Ladeanimation (blockierend)

### lcdlib.Loading(text="LADEN", row=None, interval_ms=200)

Ladeanimation (nicht blockierend)

### lcdlib.status(items, title=None)

Mehrere Werte anzeigen

### lcdlib.value(label, val, row=0, unit="", decimals=None, align="left")

Eine Wertzeile

### lcdlib.temperature(t, x=0, y=0, unit="C", decimals=1, label=None)

Temperatur mit °-Zeichen

### lcdlib.battery(level, x=None, y=0, show_percent=False)

Batteriesymbol

### lcdlib.icon(name, x, y)

Eingebautes Symbol

### lcdlib.Timer(countdown_s=None)

Stoppuhr / Countdown

### lcdlib.clock(x=0, y=0, seconds=True, date=False)

Uhrzeit anzeigen

### lcdlib.ScrollText(text, row=0, x=0, width=None, speed_ms=300, gap=4)

Lauftext (nicht blockierend)

### lcdlib.scroll_text(text, row=0, loops=1, speed_ms=300)

Lauftext (blockierend)

### lcdlib.no_tone(pin=None)

Ton am Pin sofort aus (pin darf auch fehlen).

## lcdlib – Fehler-Hilfe

### lcdlib.explain(error, names=None)

Erklärung zu einer Ausnahme als Text (z. B. in try/except: print(...)). Geht auch mit dem Text einer Fehlermeldung.

### lcdlib.erklaere(fehler=None, names=None)

Fehler auf Deutsch erklären (ausgeben). Drei Arten: lcdlib.erklaere() den letzten Fehler (aus Menü/run) lcdlib.erklaere("NameError: ...") eine eingefügte rote Meldung except Exception as e: lcdlib.erklaere(e) in eigenem try/except

### lcdlib.warum()

Warum ist das Programm abgestürzt? Erklärt den letzten Fehler.

### lcdlib.fehlerhilfe(an=True)

Fehler in Menü- und Tastenfunktionen automatisch erklären (Standard: an).

### lcdlib.credits(lines, speed=0.7, center=True, loops=1, skip=True)

Text von unten nach oben durchlaufen lassen (Abspann). speed = Sekunden pro Zeile. Taste bricht ab (skip=True).

### lcdlib.sleep_ms(ms)

Warten, während Tasten weiter gelesen werden.

## lcdlib – Konstanten

- `lcdlib.PRESS` = 'press'
- `lcdlib.RELEASE` = 'release'
- `lcdlib.HOLD` = 'hold'
- `lcdlib.REPEAT` = 'repeat'
- `lcdlib.EXIT` = '__exit__'

## sound – `from lcdlib import sound`

### sound.report(message)

Ton-Fehler melden (Überschrift TON-FEHLER statt LCD ERROR).

### sound.init(pin=None, bclk=None, lrc=None, din=None, volume=7, i2s_id=0)

Tonausgabe starten.

### sound.deinit()

Tonausgabe beenden und Pins freigeben.

### sound.is_ready()

Beenden / gestartet? / "pwm" oder "i2s"

### sound.kind()

"pwm", "i2s" oder None.

### sound.beep(hz=1000, ms=100)

Kurzer Piep (wartet, bis er fertig ist).

### sound.tone(hz, ms=None, wait=False)

Ton mit Frequenz hz. ms=None: Dauerton bis stop().

### sound.no_tone(pin=None)

Ton aus (wie noTone() bei Arduino). pin wird nur der Ähnlichkeit wegen angenommen.

### sound.play(melody, tempo=120, wait=False, loop=False)

Melodie spielen.

### sound.effect(name, wait=False)

Eingebauten Ton spielen: sound.effects() zeigt alle Namen.

### sound.effects()

Namen der eingebauten Töne.

### sound.play_wav(path, wait=True)

WAV-Datei abspielen (nur mit I2S-Verstärker). Unkomprimiert, 8 oder 16 Bit, mono oder stereo. Gut: 16 Bit, 16000 Hz, mono. Dateien auf der SD-Karte: "/sd/name.wav".

### sound.wav_info(path)

(Abtastrate, Bit, Kanäle, Sekunden) einer WAV-Datei oder None.

### sound.stop()

Ton/Melodie/WAV sofort beenden.

### sound.is_playing()

Läuft noch? / Warten bis fertig

### sound.wait()

Warten, bis die laufende Melodie fertig ist.

### sound.update(now=None)

Hintergrund-Wiedergabe weiterführen. Läuft automatisch in Menüs, lcdlib.update() und lcdlib.sleep_ms(); nur in Schleifen mit time.sleep() selbst aufrufen.

### sound.volume(level=None)

Lautstärke 0..10 setzen oder (ohne Angabe) abfragen.

### sound.mute(on=True)

Stumm schalten (on=False: wieder an).

### sound.is_muted()

Stumm

### sound.feedback(on=True, keys=True, errors=True)

Töne bei Bedienung: Klick bei Tastendruck, Ton bei Fehlern/Warnungen. Spielt gerade eine Melodie, wird sie für Klicks nicht unterbrochen.

### sound.noTone(pin=None)

Ton aus (wie noTone() bei Arduino). pin wird nur der Ähnlichkeit wegen angenommen.

## piezo – `from lcdlib import piezo`

### piezo.bereit(pin)

Pin schon vorher vorbereiten (optional). Dann ist auch der allererste Ton ohne jede Verzögerung da.

### piezo.an(pin, hz=STANDARD_HZ)

Ton an – bleibt an, bis piezo.aus(pin) kommt. Kehrt sofort zurück.

### piezo.aus(pin=None)

Ton aus. Ohne Pin: alle Piezos aus.

### piezo.ton(pin, hz, ms=None)

Ton mit Frequenz hz. Mit ms: so lange spielen, dann aus (wartet). Ohne ms: Dauerton wie piezo.an().

### piezo.piep(pin, ms=100, hz=STANDARD_HZ)

Kurzer Piep (Standard: 100 ms).

### piezo.pause(ms)

Einfach warten (für Melodien zwischen zwei Tönen).

### piezo.alarm(pin, mal=3, hz=2500)

Alarm: mehrmals schnell piepen.

### piezo.melodie(pin, noten, tempo=120)

Melodie spielen (wartet bis fertig). noten: "C4 E4 G4 C5:2" (Notenschrift wie bei sound.play) oder Liste [(Hz, ms), ...] – Hz 0 ist eine Pause.

### piezo.lautstaerke(stufe=None)

Lautstärke 0 (still) bis 10 (laut). Ohne Zahl: aktuelle Stufe.

### piezo.aktiv(pin)

Für einen AKTIVEN Summer (piept von selbst, wenn Strom anliegt). Danach schalten an()/aus() den Pin nur ein und aus – die Tonhöhe bestimmt dann der Summer selbst.

### piezo.ist_an(pin)

True, wenn am Pin gerade ein Ton läuft.

### piezo.ende()

Alle Piezos aus und Pins freigeben.

### piezo.on(pin, hz=STANDARD_HZ)

Ton an – bleibt an, bis piezo.aus(pin) kommt. Kehrt sofort zurück.

### piezo.off(pin=None)

Ton aus. Ohne Pin: alle Piezos aus.

### piezo.beep(pin, ms=100, hz=STANDARD_HZ)

Kurzer Piep (Standard: 100 ms).

### piezo.tone(pin, hz, ms=None)

Ton mit Frequenz hz. Mit ms: so lange spielen, dann aus (wartet). Ohne ms: Dauerton wie piezo.an().

### piezo.melody(pin, noten, tempo=120)

Melodie spielen (wartet bis fertig). noten: "C4 E4 G4 C5:2" (Notenschrift wie bei sound.play) oder Liste [(Hz, ms), ...] – Hz 0 ist eine Pause.

### piezo.volume(stufe=None)

Lautstärke 0 (still) bis 10 (laut). Ohne Zahl: aktuelle Stufe.

### piezo.prepare(pin)

Pin schon vorher vorbereiten (optional). Dann ist auch der allererste Ton ohne jede Verzögerung da.

### piezo.active(pin)

Für einen AKTIVEN Summer (piept von selbst, wenn Strom anliegt). Danach schalten an()/aus() den Pin nur ein und aus – die Tonhöhe bestimmt dann der Summer selbst.

### piezo.is_on(pin)

True, wenn am Pin gerade ein Ton läuft.

### piezo.stop(pin=None)

Ton aus. Ohne Pin: alle Piezos aus.

### piezo.deinit()

Alle Piezos aus und Pins freigeben.

## rtc – `from lcdlib import rtc`

### rtc.report(message, title="LCD ERROR")

Leichten Fehler melden. Gibt False zurück (für 'return report(...)'). title: Überschrift der Meldung (z. B. "TON-FEHLER").

### rtc.init(sda=None, scl=None, chip=None, summer_time=True, sync=True, i2c=None)

Uhrzeitmodul starten.

### rtc.deinit()

Modulname / gestartet? / beenden

### rtc.is_ready()

Modulname / gestartet? / beenden

### rtc.chip()

Name des Moduls ("DS3231", "DS1307", "PCF8563") oder None.

### rtc.now()

Aktuelle Zeit (Jahr, Monat, Tag, Stunde, Minute, Sekunde) oder None.

### rtc.now_str(seconds=True)

Datum und Uhrzeit als Text: "03.12.2026 14:30:05".

### rtc.date_str()

"03.12.2026" / "14:30:05"

### rtc.time_str(seconds=True)

"03.12.2026" / "14:30:05"

### rtc.weekday()

0 = Montag ... 6 = Sonntag (oder None).

### rtc.weekday_name(short=False)

"Mittwoch" (oder "MI" mit short=True).

### rtc.is_summer_time()

Gilt gerade Sommerzeit?

### rtc.lost_power()

True, wenn die Uhrzeit nicht stimmen kann (neues Modul, Knopfzelle leer).

### rtc.temperature()

Temperatur im Modul in °C (nur DS3231, sonst None).

### rtc.geth()

Stunde (0..23) lesen, z. B. h = rtc.geth().

### rtc.getm()

Minute (0..59) lesen, z. B. m = rtc.getm().

### rtc.gets()

Sekunde (0..59) lesen, z. B. s = rtc.gets().

### rtc.seth(hour)

Stunde stellen (0..23), z. B. rtc.seth(14). Minute und Sekunde bleiben.

### rtc.setm(minute)

Minute stellen (0..59), z. B. rtc.setm(30).

### rtc.sets(second)

Sekunde stellen (0..59), z. B. rtc.sets(0).

### rtc.set(year, month=None, day=None, hour=0, minute=0, second=0)

Uhr stellen, Zeit wie auf der Wanduhr (Sommerzeit wird berücksichtigt).

### rtc.set_with_buttons(title="UHR STELLEN")

Datum und Uhrzeit mit den Tasten einstellen. True = gespeichert.

### rtc.sync_system()

Systemuhr des ESP32 nach dem Modul stellen (macht init() automatisch).

### rtc.sync_ntp(utc_offset=1, host=None)

Uhr aus dem Internet stellen (vorher WLAN verbinden, z. B. mit transfer.connect(...)). utc_offset=1: Deutschland (MEZ); die Sommerzeit kommt automatisch dazu, wenn summer_time=True.

### rtc.update(now=None)

Systemuhr nachstellen, falls fällig (läuft automatisch in Menüs, lcdlib.update() und lcdlib.sleep_ms()).

## sd – `from lcdlib import sd`

### sd.init(sck=None, miso=None, mosi=None, cs=None, mount=None, freq=None, slot=None, folder=None)

SD-Karte starten und unter /sd einhängen.

### sd.deinit()

SD-Karte aushängen (vor dem Herausziehen!).

### sd.is_mounted()

### sd.path(name="")

Pfad auf der Karte: path("daten.csv") -> "/sd/daten.csv".

### sd.info()

Speicherplatz: {"total": Bytes, "free": Bytes, "used": Bytes, "percent": %}

### sd.format(confirm=None)

SD-Karte formatieren (FAT). ALLE DATEN WERDEN GELÖSCHT!

### sd.format_size(n)

Bytes lesbar: 1536 -> "1.5 KB".

### sd.root()

### sd.exists(name)

Prüfen

### sd.is_dir(name)

Prüfen

### sd.size(name)

Prüfen

### sd.create(name, overwrite=False)

Leere Datei anlegen. Existiert sie schon, bleibt sie erhalten (außer overwrite=True).

### sd.write(name, data)

Datei (neu) schreiben. data: Text oder Bytes.

### sd.append(name, data, newline=False)

Daten an eine Datei anhängen (Datei wird angelegt, falls nötig).

### sd.read(name, size=None, offset=0, binary=False)

Datei lesen. size=None: ganze Datei (Vorsicht bei großen Dateien!).

### sd.read_lines(name, start=0, count=None)

Zeilen einzeln lesen (Generator, spart RAM). for zeile in sd.read_lines("log.txt"): ...

### sd.count_lines(name)

Letzte Zeilen / Zeilenzahl

### sd.tail(name, count=5)

Die letzten 'count' Zeilen (ohne die ganze Datei zu laden).

### sd.copy(src, dst)

Kopieren

### sd.delete(name)

Datei löschen (Ordner: rmdir).

### sd.rename(old, new)

Löschen / Umbenennen

### sd.listdir(folder="", details=False)

Inhalt eines Ordners. details=True: Liste von (name, ist_ordner, größe).

### sd.mkdir(folder)

Ordner anlegen (auch verschachtelt: "a/b/c").

### sd.rmdir(folder, recursive=False)

Ordner löschen. recursive=True löscht auch den Inhalt.

### sd.CSVFile(name, columns=None, delimiter=None, decimal=None)

CSV für Excel

Benutzung: `datei = sd.CSVFile(…)`, dann:

- `datei.add(data)` – Zeile anhängen. data: dict (Spaltenname -> Wert) oder Liste. Datum/Uhrzeit werden automatisch gefüllt.
- `datei.header()`
- `datei.last(count=1)`
- `datei.rows(as_dict=True, numbers=True)` – Alle Datenzeilen (Generator). numbers=True wandelt Zahlen um.

### sd.log(name, data, columns=None)

Kurzform: Messwerte mit Datum/Uhrzeit an eine CSV-Datei anhängen.

### sd.choose_file(folder="", title="DATEI WÄHLEN", ending=None, folders=True)

Datei per Menü auswählen. Gibt den Pfad (relativ zur Karte) oder None. ending: z. B. ".csv" um nur CSV-Dateien zu zeigen.

### sd.show_file(name)

Datei auf dem LCD anzeigen (blockierend bis OK/←).

### sd.show_info()

Speicherplatz auf dem LCD anzeigen.

### sd.input_filename(title="DATEINAME", ending=".csv", max_length=12)

Dateinamen mit der Tastatur eingeben (Leerzeichen werden zu _).

### sd.TextViewer(name)

Textdatei zeilenweise anzeigen. ↑/↓ scrollen, ←/→ seitlich, OK/← zurück.

Benutzung: `viewer = sd.TextViewer(…)`, dann:

- `viewer.close(result=None)`
- `viewer.on(button, func)` – Eigene Funktion für eine Taste festlegen (überschreibt Standard). Die Funktion bekommt keine Argumente.
- `viewer.refresh()`

## transfer – `from lcdlib import transfer`

### transfer.connect(ssid, password, timeout_s=15, show=True)

Mit einem WLAN verbinden. Gibt die IP-Adresse zurück oder None. show=True: Fortschritt auf dem LCD anzeigen (falls gestartet).

### transfer.is_connected()

WLAN-Status

### transfer.ip()

WLAN-Status

### transfer.disconnect()

WLAN-Status

### transfer.sync_time(utc_offset_h=1)

Uhrzeit per NTP aus dem Internet holen (für Datum/Uhrzeit in CSV). utc_offset_h: 1 = Winterzeit Deutschland, 2 = Sommerzeit.

### transfer.configure(ip=None, port=None, device=None, timeout=None)

Standardziel festlegen, damit send() ohne ip/port auskommt.

### transfer.send(ip=None, port=None, data=None, device=None, timeout=None, **einstellungen)

Datensatz an den Computer senden. Gibt True/False zurück.

### transfer.auto(interval_s, data_func, ip=None, port=None, on_result=None)

Automatisch senden

### transfer.AutoSender(interval_s, data_func, ip=None, port=None, on_result=None)

Sendet automatisch alle 'interval_s' Sekunden. auto = lcdlib.transfer.auto(10, lambda: {"Temperatur": messen()}) while True: auto.update() # nicht blockierend

Benutzung: `sender = transfer.AutoSender(…)`, dann:

- `sender.send_now()`
- `sender.start()`
- `sender.stop()`
- `sender.update()` – Sendet, wenn das Intervall abgelaufen ist. Gibt True/False zurück, wenn gesendet wurde, sonst None.

### transfer.send_on_button(button, data_func, ip=None, port=None, show=True)

Bei Druck auf 'button' Daten senden (z. B. "ok"). Funktioniert, solange lcdlib.update() oder ein Menü läuft.

### transfer.get_last_error()

Letzter Fehlertext

### transfer.session(ip, port, lines, timeout=None)

Mehrere JSON-Zeilen über eine Verbindung senden, nach jeder Zeile auf "OK" warten. Gibt True/False zurück.

### transfer.send_lists(ip=None, port=None, lists=None, show=True)

Alle gespeicherten Listen senden (wie lcdlib.send_lists).

## oled – `from lcdlib import oled`

### oled.init(sda=None, scl=None, address=None, sda2=None, scl2=None, address2=None, count=None, chip="SSD1306", height=64, gap=0, swap=False, flip=False, freq=400000, i2c=None, i2c2=None)

OLED(s) starten. Ohne Angaben wird automatisch gesucht.

### oled.deinit()

OLEDs vergessen (beim nächsten Befehl wird neu gesucht).

### oled.is_ready()

True, wenn die OLEDs gestartet sind.

### oled.text_width(text, size=1)

Breite eines Textes in Punkten (Emojis {name} mitgezählt).

### oled.print(*werte, sep=" ", size=1)

Text ausgeben wie in Thonny: Zeile für Zeile, ist das OLED voll, rutscht alles nach oben. size=2: doppelt so groß.

### oled.print_line(row, text="", align="left", size=1, display=None, invert=False)

Eine Zeile neu schreiben (der Rest der Zeile wird gelöscht). row: 0 = oben (bei size=1 gibt es 8 Zeilen: 0 bis 7, bei size=2: 0 bis 3) align: "left", "center" oder "right" display: 1 = nur linkes OLED, 2 = nur rechtes (weglassen = ganze Breite)

### oled.print_at(x, y, text, size=1, display=None, invert=False)

Text an eine Stelle in PUNKTEN schreiben (x nach rechts, y nach unten). x=None: waagrecht in die Mitte, y=None: senkrecht in die Mitte. Bei zwei OLEDs geht x von 0 bis 255 (rechtes OLED ab 128). Mehrere Zeilen mit "\n". Der Hintergrund des Textes wird gelöscht.

### oled.clear(display=None)

Alles löschen (oder nur display=1 / display=2).

### oled.emoji(name, x=None, y=None, size=None, display=None, invert=False)

Emoji zeichnen. Ohne x/y: genau in die Mitte – bei zwei OLEDs also halb aufs linke, halb aufs rechte OLED. size: Größe in Punkten (weglassen = so hoch wie das OLED, also 64) x, y: linke obere Ecke in Punkten display: 1 = Mitte des linken OLEDs, 2 = Mitte des rechten Alle Namen: oled.emojis()

### oled.emojis(show=True)

Alle Emoji-Namen. show=True: auch in der Kommandozeile anzeigen.

### oled.emoji_demo(pause_ms=1500, names=None)

Alle Emojis nacheinander mit Namen zeigen – zum Aussuchen.

### oled.scroll_text(text, y=None, size=2, loops=1, speed_ms=20, step=2, display=None, invert=False, richtung="links")

Lauftext – bei zwei OLEDs über BEIDE hinweg. Emojis gehen auch: oled.scroll_text("Gewonnen {pokal} {herz}") richtung: "links" (Standard, von rechts nach links), "rechts", "hoch" (von unten nach oben, wie ein Abspann) oder "runter" y: obere Kante in Punkten (weglassen = Mitte); size: 1 bis 8 (Standard 2) loops: wie oft durchlaufen; speed_ms: Wartezeit pro Schritt; step: Punkte pro Schritt (größer = schneller)

### oled.hin_und_her(text, mal=2, size=2, y=None, speed_ms=20, step=2, display=None, invert=False)

Text wandert hin und her (wie ein Ball, der an den Rändern abprallt). Ist der Text breiter als die Fläche, wird er hin und her geschoben, damit man alles lesen kann. Bei zwei OLEDs über beide hinweg.

### oled.emoji_lauf(name, richtung="rechts", size=None, y=None, loops=1, speed_ms=20, step=2, display=None, invert=False)

Emoji läuft über das OLED – bei zwei OLEDs über BEIDE hinweg. richtung: "rechts" (Standard), "links", "hoch" oder "runter" size: Größe in Punkten (weglassen = so hoch wie das OLED) Beispiel: oled.emoji_lauf("herz", size=32)

### oled.huepfen(name, mal=3, size=None, hoehe=None, display=None, speed_ms=30)

Emoji hüpft auf und ab (mal = wie oft). hoehe: Sprunghöhe in Punkten (weglassen = automatisch)

### oled.wackeln(name, mal=3, size=None, display=None, speed_ms=80)

Emoji wackelt hin und her (z. B. "wütend" oder "nein").

### oled.animationen(show=True)

Alle Namen der fertigen Animationen (oled.animation("...")). show=True: auch in der Kommandozeile anzeigen.

### oled.animation(name, mal=1, size=None, x=None, y=None, display=None, tempo=100)

Fertige Smiley-Animation abspielen (wartet, bis sie fertig ist). Namen: oled.animationen() – z. B. "blinzeln", "zwinkern", "kneifen" (Augen zusammenkneifen), "weinen" (Tränen laufen), "lachen", "schlafen", "verliebt", "herz" (Herzschlag), "wütend", "überrascht", "nicken" ... mal: wie oft; size: Größe in Punkten (weglassen = so groß wie möglich) display: 1 = linkes, 2 = rechtes OLED (weglassen = Mitte) tempo: 100 = normal, 200 = doppelt so schnell, 50 = halb so schnell

### oled.blinken(mal=3, ms=300)

Das ganze Bild blinkt (aus – an), z. B. um auf etwas aufmerksam zu machen.

### oled.pixel(x, y, color=1)

Einen Punkt setzen (color=1) oder löschen (color=0).

### oled.get_pixel(x, y)

1, wenn der Punkt leuchtet, sonst 0.

### oled.line(x0, y0, x1, y1, color=1)

Linie von (x0, y0) nach (x1, y1).

### oled.rect(x, y, w, h, fill=False, color=1)

Rechteck (fill=True: gefüllt; color=0 löscht den Bereich).

### oled.circle(x, y, r, fill=False, color=1)

Kreis um (x, y) mit Radius r (fill=True: gefüllt).

### oled.show()

Gezeichnetes anzeigen (nur nötig nach oled.auto_show(False)).

### oled.auto_show(on=True)

False: erst alles zeichnen, dann mit oled.show() auf einmal zeigen (schneller, kein Flackern bei vielen Befehlen hintereinander).

### oled.contrast(value)

Helligkeit 0 (dunkel) bis 255 (hell).

### oled.invert(on=True)

True: dunkle Schrift auf hellem Grund.

### oled.flip(on=True)

True: Bild um 180° drehen (OLED steht auf dem Kopf).

### oled.on()

OLED wieder einschalten.

### oled.off()

OLED ausschalten (Bild bleibt gespeichert, oled.on() zeigt es wieder).

### oled.width()

Breite in Punkten: 128 (ein OLED) oder 256 (zwei OLEDs).

### oled.height()

Höhe in Punkten: 64 (oder 32).

### oled.count()

Anzahl der OLEDs (0, 1 oder 2).

### oled.info()

Zeigt, welche OLEDs gefunden wurden.

### oled.lauftext(text, y=None, size=2, loops=1, speed_ms=20, step=2, display=None, invert=False, richtung="links")

Lauftext – bei zwei OLEDs über BEIDE hinweg. Emojis gehen auch: oled.scroll_text("Gewonnen {pokal} {herz}") richtung: "links" (Standard, von rechts nach links), "rechts", "hoch" (von unten nach oben, wie ein Abspann) oder "runter" y: obere Kante in Punkten (weglassen = Mitte); size: 1 bis 8 (Standard 2) loops: wie oft durchlaufen; speed_ms: Wartezeit pro Schritt; step: Punkte pro Schritt (größer = schneller)

### oled.emoji_laufen(name, richtung="rechts", size=None, y=None, loops=1, speed_ms=20, step=2, display=None, invert=False)

Emoji läuft über das OLED – bei zwei OLEDs über BEIDE hinweg. richtung: "rechts" (Standard), "links", "hoch" oder "runter" size: Größe in Punkten (weglassen = so hoch wie das OLED) Beispiel: oled.emoji_lauf("herz", size=32)

### oled.anim(name, mal=1, size=None, x=None, y=None, display=None, tempo=100)

Fertige Smiley-Animation abspielen (wartet, bis sie fertig ist). Namen: oled.animationen() – z. B. "blinzeln", "zwinkern", "kneifen" (Augen zusammenkneifen), "weinen" (Tränen laufen), "lachen", "schlafen", "verliebt", "herz" (Herzschlag), "wütend", "überrascht", "nicken" ... mal: wie oft; size: Größe in Punkten (weglassen = so groß wie möglich) display: 1 = linkes, 2 = rechtes OLED (weglassen = Mitte) tempo: 100 = normal, 200 = doppelt so schnell, 50 = halb so schnell

---

438 Befehle insgesamt.
