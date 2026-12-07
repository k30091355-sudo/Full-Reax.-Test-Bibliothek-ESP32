# Vergleich mit anderen LCD-Bibliotheken

lcdlib wurde mit den bekanntesten Bibliotheken für I²C-Zeichen-LCDs und
mit Menü-Bibliotheken verglichen und an deren Befehle angepasst:

| Bibliothek | Plattform | Sprache |
|---|---|---|
| **LiquidCrystal_I2C** | Arduino (auch ESP32 mit Arduino-IDE) | C++ |
| **python_lcd** (`I2cLcd`/`LcdApi`) | MicroPython | Python |
| **RPLCD** (`CharLCD`) | Raspberry Pi | Python |
| **Adafruit CircuitPython CharLCD** (`Character_LCD_I2C`) | CircuitPython | Python |
| **lcdlib** (dieses Repository) | MicroPython auf ESP32 | Python |

## Funktionen im Überblick

| Funktion | LiquidCrystal_I2C | python_lcd | RPLCD | **lcdlib** |
|---|:-:|:-:|:-:|:-:|
| Text schreiben, Cursor setzen, löschen | ✔ | ✔ | ✔ | ✔ |
| Cursor/Blinken, Beleuchtung, Display aus | ✔ | ✔ | ✔ | ✔ |
| Eigene Zeichen (8 Stück) | ✔ | ✔ | ✔ | ✔ + automatische Verwaltung |
| Automatischer Zeilenumbruch | ✘ | ✔ | ✔ | ✔ (`overflow="wrap"`) |
| Richtige Zeilenreihenfolge bei 20×4 beim Weiterschreiben | ✘ (1→3→2→4) | ✔ | ✔ | ✔ |
| ä ö ü ß ° direkt im Text | ✘ | ✘ | teilweise (Zeichentabelle) | ✔ |
| Ä Ö Ü (fehlen im LCD-ROM A00) | ✘ | ✘ | ✘ | ✔ (eigene Zeichen) |
| Nur geänderte Zeichen senden (kein Flackern) | ✘ | ✘ | ✘ | ✔ |
| Mehrere Bytes pro I²C-Übertragung | ✘ | ✘ | ✘ | ✔ |
| Text zentrieren / rechtsbündig / kürzen | ✘ | ✘ | ✘ | ✔ |
| Verständliche Fehlermeldungen (deutsch) | ✘ | ✘ | ✘ | ✔ |
| Automatische I²C-Adresssuche | ✘ | ✘ | ✘ | ✔ |
| Wiederholung bei I²C-Störung | ✘ | ✘ | ✘ | ✔ (`i2c_retries`) |
| Andere Adapter-Belegung | über Konstruktor | im Quelltext ändern | ✘ | ✔ (`pin_map`) |
| LCD nach Störung neu starten, Inhalt bleibt | ✘ | ✘ | ✘ | ✔ (`reinit()`) |
| Tasten (Entprellung, Halten, Wiederholen) | ✘ | ✘ | ✘ | ✔ |
| Menüs, Untermenüs | ✘ | ✘ | ✘ | ✔ |
| Buchstaben- und Zahlentastatur | ✘ | ✘ | ✘ | ✔ |
| Formulare, Seiten, Dialoge, Fortschritt | ✘ | ✘ | ✘ | ✔ |
| WLAN-Übertragung → Excel | ✘ | ✘ | ✘ | ✔ |
| SD-Karte mit Dateiauswahl am LCD | ✘ | ✘ | ✘ | ✔ |
| PC-Simulator und Emulator-Tests | ✘ | ✘ | ✘ | ✔ |

Stand der Angaben: übliche Standardversionen der jeweiligen Bibliotheken.
Einzelne Forks können mehr können.

Adafruit CircuitPython CharLCD liegt bei den LCD-Grundfunktionen etwa auf
dem Stand von RPLCD (Text mit `\n`, Cursor, Blinken, Licht, Scrollen,
Schreibrichtung, eigene Zeichen). Wie die anderen hat es keine
Änderungserkennung, keine Umlaute und keine Menüs.

## Vergleich mit Menü-Bibliotheken

Für Menüs auf Zeichen-LCDs gibt es eigene Bibliotheken, vor allem für
Arduino. Verglichen wurde mit **LcdMenu**, **LiquidMenu** und
**ArduinoMenu** (Standardfunktionen laut deren Dokumentation):

| Funktion | LcdMenu | LiquidMenu | ArduinoMenu | **lcdlib** |
|---|:-:|:-:|:-:|:-:|
| Sprache | C++ | C++ | C++ | **MicroPython** |
| Menüs mit Untermenüs | ✔ | ✔ | ✔ | ✔ (automatisch Zurück) |
| Funktion bei Auswahl | ✔ | ✔ | ✔ | ✔ |
| Schalter AN/AUS im Menü | ✔ | über Variablen | ✔ | ✔ `add_toggle()` |
| Auswahlliste im Menü | ✔ | über Variablen | ✔ | ✔ `add_list()` |
| Zahlenbereich im Menü | ✔ | über Variablen | ✔ | ✔ `add_range()` |
| Live-Werte im Menü | teilweise | ✔ | ✔ | ✔ `status=funktion`, `refresh_ms` |
| Energiesparen / Licht aus nach Zeit | teilweise | ✘ | ✔ (Idle-Funktion) | ✔ `set_idle()` |
| Texteingabe | ✔ (Zeichen mit ↑↓) | ✘ | ✔ (Textfeld) | ✔ **Tastatur-Raster** mit Markierung |
| Eigene Zahlentastatur, PIN | ✘ | ✘ | ✘ | ✔ |
| Formulare mit `<--` / `-->` | ✘ | ✘ | ✘ | ✔ |
| Dialoge (Ja/Nein, Meldung, Fortschritt) | ✘ | ✘ | teilweise | ✔ |
| Deutsche Umlaute inkl. Ä Ö Ü | ✘ | ✘ | ✘ | ✔ |
| Tasten-Entprellung eingebaut | teilweise | ✘ | ✔ | ✔ |
| Am PC ohne Hardware testbar | ✘ | ✘ | ✘ | ✔ Simulator |

**Aus dem Vergleich übernommen:** Werte direkt im Menü ändern
(`add_toggle`, `add_list`, `add_range`) und Energiesparen (`set_idle`).
Beispiel: [`examples/schwer/15_einstellungen.py`](../examples/schwer/15_einstellungen.py)

```python
menu = lcdlib.Menu("EINSTELLUNGEN")
menu.add_toggle("WLAN", True)                      # OK / ← / → schaltet
menu.add_list("MODUS", ["AUTO", "MANUELL", "AUS"]) # ← / → blättert
menu.add_range("HELL", 50, 0, 100, step=10, unit="%")
menu.run()
print(menu.get_value("HELL"))
lcdlib.set_idle(30)        # nach 30 s Licht aus, erster Tastendruck weckt
```

## Geschwindigkeit (gemessen)

`python tools\benchmark.py` misst im Emulator die I²C-Übertragungen. Die
klassische Methode schickt – wie python_lcd und LiquidCrystal_I2C – jedes
Halbbyte als eigene Übertragung und zeichnet bei Änderungen den ganzen
Bildschirm neu (mit `clear()`).

| Szenario (20×4, 100 kHz) | klassisch | lcdlib | Faktor |
|---|---:|---:|---:|
| Messwert-Anzeige, 60 Updates | 11 760 Bytes, ≈ 3,7 s | 808 Bytes, ≈ 0,1 s | ≈ 38× |
| Menü scrollen, 20 Schritte | 3 120 Bytes, ≈ 1,0 s | 784 Bytes, ≈ 0,1 s | ≈ 11× |
| Uhr, 60 Sekunden (nur Sekunden ändern sich) | 2 160 Bytes, ≈ 0,6 s | 828 Bytes, ≈ 0,1 s | ≈ 6× |

Reine Buszeit ohne Python-Rechenzeit. Wichtiger als die Zeit ist der
sichtbare Effekt: Kein `clear()` bedeutet **kein Flackern**.

Warum ist lcdlib schneller?
1. **Bildpuffer mit Vergleich:** Jede Änderung landet zuerst im Puffer. Zum
   LCD gehen nur Zeichen, die sich wirklich geändert haben.
2. **Gebündelte Übertragung:** Ein Zeichen braucht 4 PCF8574-Bytes. lcdlib
   schickt eine ganze Folge von Zeichen in **einer** I²C-Übertragung statt
   in 4 einzelnen pro Zeichen.
3. **Cursor-Sprünge sparen:** Liegen geänderte Zeichen nebeneinander, wird
   der Cursor nur einmal gesetzt.
4. **Vorberechnete Tabelle:** Die PCF8574-Bytes für jedes Halbbyte werden
   beim Start einmal berechnet.

## Umstieg: Befehle übersetzen

Für jede der drei Bibliotheken gibt es eine **Kompatibilitätsklasse** in
`lcdlib.compat`. Bestehender Code läuft weiter, nur der Import ändert sich.
Beispiel: [`examples/schwer/14_umstieg_andere_bibliotheken.py`](../examples/schwer/14_umstieg_andere_bibliotheken.py)

### LiquidCrystal_I2C (Arduino) → lcdlib

```python
from lcdlib.compat import LiquidCrystal_I2C
lcd = LiquidCrystal_I2C(0x27, 20, 4)       # wie in Arduino
lcd.init(); lcd.backlight()
lcd.setCursor(0, 0); lcd.print("Hallo")
```

| Arduino | Kompatibel (`lcd.`) | lcdlib direkt |
|---|---|---|
| `LiquidCrystal_I2C lcd(0x27,20,4)` | `LiquidCrystal_I2C(0x27, 20, 4)` | `lcdlib.init(cols=20, rows=4, address=0x27)` |
| `lcd.init()` / `lcd.begin(20,4)` | `init()` / `begin(20, 4)` | – |
| `lcd.clear()` | `clear()` | `lcdlib.clear()` |
| `lcd.home()` | `home()` | `lcdlib.home()` |
| `lcd.setCursor(x, y)` | `setCursor(x, y)` | `lcdlib.set_cursor(x, y)` |
| `lcd.print("Text")` | `print("Text")` | `lcdlib.print("Text")` |
| `lcd.print(255, HEX)` | `print(255, 16)` | `lcdlib.print("{:X}".format(255))` |
| `lcd.write(0)` | `write(0)` | `lcdlib.write_char(0)` |
| `lcd.cursor()` / `noCursor()` | gleich | `lcdlib.cursor_on()` / `cursor_off()` |
| `lcd.blink()` / `noBlink()` | gleich | `lcdlib.cursor_blink(True/False)` |
| `lcd.display()` / `noDisplay()` | gleich | `lcdlib.display_on()` / `display_off()` |
| `lcd.backlight()` / `noBacklight()` | gleich | `lcdlib.backlight_on()` / `backlight_off()` |
| `lcd.setBacklight(1)` | gleich | `lcdlib.backlight(True)` |
| `lcd.scrollDisplayLeft()` | gleich | `lcdlib.scroll_left()` |
| `lcd.autoscroll()` | gleich | `lcdlib.autoscroll(True)` |
| `lcd.leftToRight()` / `rightToLeft()` | gleich | `lcdlib.left_to_right()` / `right_to_left()` |
| `lcd.createChar(0, bytes)` | `createChar(0, liste)` | `lcdlib.create_char(0, liste)` |
| `lcd.command(0x01)` | `command(0x01)` | `lcdlib.command(0x01)` |

### python_lcd (MicroPython) → lcdlib

```python
from lcdlib.compat import I2cLcd           # statt: from i2c_lcd import I2cLcd
lcd = I2cLcd(i2c, 0x27, 4, 20)             # Achtung: ZEILEN vor SPALTEN
lcd.putstr("Hallo\nWelt")
```

| python_lcd | lcdlib direkt |
|---|---|
| `I2cLcd(i2c, 0x27, 4, 20)` | `lcdlib.init(cols=20, rows=4, address=0x27)` |
| `lcd.putstr("Text")` | `lcdlib.print("Text")` |
| `lcd.putchar("A")` | `lcdlib.print("A")` |
| `lcd.move_to(x, y)` | `lcdlib.set_cursor(x, y)` |
| `lcd.clear()` | `lcdlib.clear()` |
| `lcd.show_cursor()` / `hide_cursor()` | `lcdlib.cursor_on()` / `cursor_off()` |
| `lcd.blink_cursor_on()` / `off()` | `lcdlib.cursor_blink(True/False)` |
| `lcd.display_on()` / `display_off()` | gleich |
| `lcd.backlight_on()` / `backlight_off()` | gleich |
| `lcd.custom_char(0, bytearray(...))` | `lcdlib.create_char(0, [...])` |
| `lcd.hal_write_command(c)` | `lcdlib.command(c)` |

### Adafruit CircuitPython CharLCD → lcdlib

```python
from lcdlib.compat import Character_LCD_I2C
lcd = Character_LCD_I2C(i2c, 20, 4)        # SPALTEN, ZEILEN
lcd.message = "Hallo\nWelt"
```

| Adafruit | lcdlib direkt |
|---|---|
| `Character_LCD_I2C(i2c, 20, 4, address=0x27)` | `lcdlib.init(cols=20, rows=4, address=0x27)` |
| `lcd.message = "Text"` | `lcdlib.print("Text")` |
| `lcd.cursor_position(spalte, zeile)` | `lcdlib.set_cursor(spalte, zeile)` |
| `lcd.cursor = True` / `lcd.blink = True` | `lcdlib.cursor_on()` / `cursor_blink(True)` |
| `lcd.backlight = False` | `lcdlib.backlight_off()` |
| `lcd.display = False` | `lcdlib.display_off()` |
| `lcd.move_left()` / `move_right()` | `lcdlib.scroll_left()` / `scroll_right()` |
| `lcd.text_direction = lcd.RIGHT_TO_LEFT` | (Text rückwärts schreiben) |
| `lcd.create_char(0, muster)` | `lcdlib.create_char(0, muster)` |
| `lcd.column_align = True` | (Zeilen in gleicher Startspalte) |

### RPLCD (Raspberry Pi) → lcdlib

```python
from lcdlib.compat import CharLCD
lcd = CharLCD("PCF8574", 0x27, cols=20, rows=4)
lcd.cursor_pos = (1, 0)                    # (ZEILE, SPALTE)
lcd.write_string("Hallo")
```

| RPLCD | lcdlib direkt |
|---|---|
| `lcd.write_string("Text")` | `lcdlib.print("Text")` |
| `lcd.cursor_pos = (zeile, spalte)` | `lcdlib.set_cursor(spalte, zeile)` ← Reihenfolge! |
| `lcd.cursor_mode = "blink"` / `"line"` / `"hide"` | `cursor_blink(True)` / `cursor_on()` / `cursor_off()` |
| `lcd.backlight_enabled = False` | `lcdlib.backlight_off()` |
| `lcd.display_enabled = False` | `lcdlib.display_off()` |
| `lcd.shift_display(-1)` | `lcdlib.scroll_left()` |
| `lcd.create_char(0, bitmap)` | `lcdlib.create_char(0, bitmap)` |
| `lcd.crlf()` | `lcdlib.set_cursor(0, zeile + 1)` |
| `lcd.close(clear=True)` | `lcdlib.clear()` |

## Was aus dem Vergleich übernommen/verbessert wurde

| Idee aus … | Umsetzung in lcdlib |
|---|---|
| python_lcd: automatischer Umbruch + `\n` | `overflow="wrap"` und `print_wrap()`; `I2cLcd.putstr` verhält sich identisch |
| RPLCD: Zeichentabellen A00/A02 | `init(rom="A00")` / `"A02"`, Umlaute werden automatisch übersetzt |
| RPLCD: `cursor_pos` als Eigenschaft | in `CharLCD` übernommen |
| Arduino: `setBacklight(wert)` | `lcdlib.backlight(True/False)` |
| Arduino-Forks: frei wählbare Adapter-Pins | `init(pin_map="ALT")` oder eigenes Dict, `backlight_active_low=True` |
| häufiges Problem aller Bibliotheken: Wackelkontakt → Absturz mit `OSError: [Errno 5] EIO` | automatische Wiederholung (`i2c_retries=2`), danach klare Meldung |
| LcdMenu / ArduinoMenu: Werte direkt im Menü | `add_toggle`, `add_list`, `add_range`, `get_value`, `values()` |
| ArduinoMenu: Idle-Funktion | `set_idle(sekunden, action=...)`, erster Tastendruck weckt nur |
| häufiges Problem: LCD zeigt nach Spannungseinbruch Müll | `lcdlib.reinit()` startet das LCD neu und stellt Text und eigene Zeichen wieder her |

## Wann eine andere Bibliothek besser passt

- **Arduino-C++-Projekt:** dort bleibt LiquidCrystal_I2C die richtige Wahl
  (lcdlib ist MicroPython).
- **Extrem wenig Speicher** (z. B. ESP8266 mit sehr großem Programm):
  python_lcd ist kleiner. lcdlib lädt Menüs/Tastaturen erst bei Bedarf;
  mit `.mpy`-Dateien reicht der RAM eines ESP32 aber gut aus.
- **Raspberry Pi mit normalem Python:** RPLCD.
