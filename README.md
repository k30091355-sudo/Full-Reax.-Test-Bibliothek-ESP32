# ESP32-LCD-UI – `lcdlib`

Eine umfangreiche **MicroPython-Bibliothek für normale I²C-Zeichen-LCDs**
(16×2 und 20×4) am **ESP32**. Sie verbindet beides:

- **A) eine ganz normale LCD-Bibliothek** (wie LiquidCrystal_I2C):
  `print`, `set_cursor`, `clear`, Cursor, Beleuchtung, eigene Zeichen,
  direkte LCD-Befehle …
- **B) fertige Benutzeroberflächen**: Auswahlmenüs mit Untermenüs,
  Buchstabentastatur, Zahlentastatur, Formulare, Seiten, Dialoge,
  Fortschrittsbalken, Statusanzeigen …

Dazu kommen zwei Zusatzmodule:
- **`lcdlib.transfer`**: Messwerte per WLAN an den Computer senden. Dort
  speichert `pc/receiver.py` sie als CSV-Datei für Excel.
- **`lcdlib.sd`**: SD-Karte (SPI, FAT32) mit Datei-, Ordner- und
  CSV-Funktionen, Dateiauswahl und Dateiansicht am LCD.

Bedient wird alles mit **fünf Tasten**: ↑ ↓ ← → OK. Sie werden **einmal**
festgelegt und gelten für alle Module.

---

## Schnellstart

```python
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

lcdlib.print_at(0, 0, "LCD FUNKTIONIERT")
```

Installation, Verkabelung und Einschränkungen: **[docs/HARDWARE.md](docs/HARDWARE.md)**
Alle Befehle: **[docs/BEFEHLE.md](docs/BEFEHLE.md)**

```
pip install mpremote
mpremote cp -r lcdlib :
mpremote run examples/01_hallo_welt.py
```

Ohne ESP32 am PC ausprobieren (Bedienung mit w/a/s/d und Enter):
```
python tools/simulator.py examples/04_menue.py
```

---

## A) Normale LCD-Programmierung

```python
lcdlib.clear()
lcdlib.print("Hallo Welt!")
lcdlib.set_cursor(0, 1)                  # x = Spalte, y = Zeile
lcdlib.print("ESP32 funktioniert")

temperatur = 22.5
lcdlib.print_at(0, 2, "TEMP: {:.1f}°C".format(temperatur))
lcdlib.print_center(3, "MITTE")

lcdlib.cursor_on(); lcdlib.cursor_blink(True)
lcdlib.backlight_off(); lcdlib.backlight_on()
lcdlib.scroll_left()

lcdlib.create_char(0, [0, 10, 31, 31, 14, 4, 0, 0])   # Herz
lcdlib.write_char(0)

lcdlib.command(0x01)                      # direktes LCD-Kommando (Low-Level)
```

- **Kein Flackern:** Es werden nur Zeichen übertragen, die sich geändert haben.
- **Deutsche Zeichen:** Ä Ö Ü ä ö ü ß ° funktionieren direkt.
- **Verständliche Fehler** statt Absturz, z. B.:
  ```
  LCD ERROR:
  Position X=21 liegt außerhalb des Displays (0..19).
  ```

## B) Benutzeroberflächen

### Auswahlmenü

```python
def sensoren():
    lcdlib.clear()
    lcdlib.print("TEMPERATUR: 23°C")
    lcdlib.wait_ok()

einstellungen = lcdlib.Menu("EINSTELLUNGEN")
einstellungen.add("HELLIGKEIT", lambda: lcdlib.counter("HELLIGKEIT", 50, 0, 100))

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("EINSTELLUNGEN", einstellungen)   # Untermenü
menu.add("SENSOREN", sensoren)             # eigene Funktion
menu.add("BEENDEN", lambda: lcdlib.EXIT)
menu.run()
```
```
┌────────────────────┐
│     HAUPTMENÜ      │
│→EINSTELLUNGEN      │
│ SENSOREN           │
│ BEENDEN            │
└────────────────────┘
```
Beliebig viele Einträge, automatisches Scrollen oder Seiten-Modus,
Untermenüs mit automatischem **ZURÜCK**, deaktivierbare Einträge,
Status rechts (AN/AUS), Symbole und Ereignisse.

### Buchstabentastatur

```python
name = lcdlib.input_text("NAME", max_length=10)
```
```
┌────────────────────┐
│NAME:MAX_       3/10│
│ABCDEFGHIJKLMNOPQRST│   die gewählte Taste ist hell hinterlegt
│UVWXYZÄÖÜß- ␣ ⌫     │   ␣ = Leerzeichen, ⌫ = Löschen
│<--              -->│   <-- zurück, --> weiter/fertig
└────────────────────┘
```

### Zahlentastatur (eigenes Raster)

```python
alter = lcdlib.input_number("ALTER", min_value=1, max_value=99)   # -> 12 (int)
```
```
┌────────────────────┐
│ALTER:12_      1..99│
│0 1 2 3 4 5 6 7 8 9 │
│                  ⌫ │
│<--              -->│
└────────────────────┘
```

### Formular

```python
form = lcdlib.Form()
form.add_text("NAME", max_length=12)
form.add_number("ALTER", min_value=1, max_value=99)
form.add_option("KLASSE", ["5A", "5B", "6A"])
werte = form.run()     # {"NAME": "MAX", "ALTER": 12, "KLASSE": "5A"}
```
Mit `<--` und `-->` geht es zwischen den Eingabeschritten vor und zurück.

### Seiten, Dialoge, Anzeigen

```python
seite = lcdlib.Page("LIVE", draw=lambda lcd: lcdlib.print_at(0, 1, messen()), refresh_ms=1000)
seite.on("ok", speichern)
lcdlib.open_page(seite)

if lcdlib.confirm("SPEICHERN?"):
    lcdlib.message("GESPEICHERT")
lcdlib.progress(80, label="LADEN...")
lcdlib.status([("TEMP", "23°C"), ("WLAN", "OK")])
```

---

## WLAN-Übertragung zum Computer (Excel)

**ESP32:**
```python
import lcdlib.transfer as transfer
transfer.connect("MeinWLAN", "passwort")
transfer.send(ip="192.168.178.50", port=5000,
              data={"Temperatur": 22.5, "Luftfeuchtigkeit": 48})
```
Senden geht auch automatisch (`transfer.auto(10, messen)`) oder per
Knopfdruck (`transfer.send_on_button("ok", messen)`).

**Computer** (Windows-CMD, Python 3, keine Zusatzpakete nötig):
```
cd pc
python receiver.py
```
Das Programm läuft dauerhaft, zeigt seine IP an und schreibt
`messdaten.csv` (Trennzeichen `;`, Dezimalkomma, passend für deutsches Excel).
Die Spalten (A Datum, B Uhrzeit, C Temperatur …) werden in
`pc/receiver_config.json` oder mit `--columns` festgelegt:
```
python receiver.py --config receiver_config.json
python receiver.py --columns "Datum,Uhrzeit,Temperatur,Luftfeuchtigkeit,Spannung"
```
Test ohne ESP32: `python send_test.py`.

## SD-Karte

```python
from lcdlib import sd
sd.init(sck=18, miso=19, mosi=23, cs=5)
sd.write("notiz.txt", "Hallo SD!")
sd.log("messung.csv", {"Temperatur": 22.5})     # mit Datum + Uhrzeit, für Excel
datei = sd.choose_file()                         # Datei per Menü wählen
sd.show_file(datei)                              # am LCD anzeigen
print(sd.info())                                 # Speicherplatz
```

---

## Beispiele

| Datei | Inhalt |
|---|---|
| `00_i2c_scanner.py` | LCD-Adresse finden |
| `01_hallo_welt.py` | Erster Test |
| `02_lcd_befehle.py` | Alle normalen LCD-Befehle |
| `03_tasten.py` | Tasten direkt abfragen |
| `04_menue.py` | Menü, Untermenüs, Seiten-Modus |
| `05_tastatur.py` | Buchstabentastatur |
| `06_zahlen.py` | Zahlentastatur, PIN |
| `07_formular.py` | Formular mit mehreren Feldern |
| `08_seiten.py` | Seiten und Navigation |
| `09_widgets.py` | Dialoge, Fortschritt, Status, Lauftext |
| `10_eigene_zeichen.py` | Eigene Zeichen und Symbole |
| `11_wlan_transfer.py` | Messwerte per WLAN zum PC |
| `12_sd_karte.py` | SD-Karte, CSV, Dateiauswahl |
| `13_komplett_app.py` | Komplette Messstation |

## Aufbau des Repositorys

```
lcdlib/
├── __init__.py        öffentliche API (alle Befehle)
├── state.py           gemeinsames LCD / Tasten / Navigator
├── core/              config, i2c, driver (HD44780), charset, glyphs, renderer, lcd, errors
├── input/             buttons (5 Tasten), cursor (Raster-Cursor)
├── menus/             screen (Navigator), menu, keyboard, form, pages
├── ui/                widgets (Dialoge, Fortschritt, Status, Timer …)
├── utils/             text, timing
├── transfer/          wifi, client (WLAN-Übertragung)
└── sd/                manager, files, csv, ui, config
pc/                    receiver.py, receiver_config.json, send_test.py
examples/              Beispielprogramme
docs/                  BEFEHLE.md, HARDWARE.md
tests/                 automatische Tests (pytest) mit LCD-Emulator
tools/                 simulator.py, fake_machine.py (Emulator), build_mpy.py
```

## Entwicklung und Tests

```
pip install pytest
python -m pytest tests          # 120+ Tests mit HD44780-Emulator
pip install mpy-cross
python tools/build_mpy.py       # MicroPython-Kompilierung prüfen
```

**Teststand:** Alles ist am PC mit einem Emulator getestet, der die echten
I²C-Bytes wie ein LCD auswertet. Ein Test auf echter Hardware (LCD, Tasten,
SD-Karte, WLAN) steht noch aus. Die Checkliste dafür steht in
[docs/HARDWARE.md](docs/HARDWARE.md).
