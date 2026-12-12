# ESP32-LCD-UI – `lcdlib`

> 💬 **KI-Support:** <https://harbor-devoted-creative-first.trycloudflare.com>
> – Fragen zur Bibliothek stellen. Nur erreichbar, solange der Support-PC
> läuft; die Adresse ändert sich bei jedem Neustart des Tunnels (Anleitung:
> [support/README.md](support/README.md#über-das-internet-erreichbar-cloudflare-link)).
> Die KI kann Fehler machen.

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
- **`lcdlib.rtc`**: Uhrzeitmodul (DS3231, DS1307, PCF8563) – Uhrzeit, die
  auch ohne Strom weiterläuft, Stellen mit den Tasten oder aus dem Internet,
  automatische Sommerzeit.
- **`lcdlib.sound`**: Ton über einen normalen Lautsprecher (I2S-Verstärker
  MAX98357A oder PWM mit Transistor/PAM8403): Piep, Melodien im Hintergrund,
  eingebaute Töne, WAV-Dateien, Tastenklicks.
- **`lcdlib.oled`**: ein oder **zwei OLEDs nebeneinander** (SSD1306/SH1106)
  für Text, **40 Emojis** (Smileys, Herz, Stern, Pokal …) in jeder Größe,
  auch genau über der Mitte beider OLEDs, und Lauftext über beide.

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

### Dokumentation

| Datei | Inhalt |
|---|---|
| **[docs/ANLEITUNG.md](docs/ANLEITUNG.md)** | **Hier anfangen: Windows-Anleitung mit Thonny**, Schritt für Schritt mit Bildern, alles per Maus – Thonny installieren, MicroPython, Bibliothek hochladen, erste Programme, Autostart, WLAN → Excel, Fehlersuche |
| [docs/ANLEITUNG_CMD.md](docs/ANLEITUNG_CMD.md) | Für Fortgeschrittene: dasselbe mit Befehlen in der Eingabeaufforderung, dazu Simulator, kompilierte Version, Tests |
| **[docs/MENUE_TASTATUR.md](docs/MENUE_TASTATUR.md)** | **Schritt für Schritt: eigenes Menü und Tastaturen** in einem leeren Programm aufsetzen – mit LCD-Bildern zu jedem Schritt |
| **[docs/SKIZZEN.md](docs/SKIZZEN.md)** | **Code-Beispiele mit Bildschirm-Skizzen** für jeden Bereich (automatisch aus dem Emulator erzeugt) |
| **[docs/BEFEHLE.md](docs/BEFEHLE.md)** | Vollständige Befehlsliste |
| **[docs/API.md](docs/API.md)** | **Alle Befehle** (über 370) mit genau den Parametern, die es gibt – automatisch aus dem Quellcode |
| **[docs/FEHLER.md](docs/FEHLER.md)** | **Jede Fehlermeldung mit Lösung** – und `lcdlib.run(An, globals())` erklärt Abstürze direkt in Thonny |
| **[docs/fehlerliste.html](docs/fehlerliste.html)** | **Fehlerliste zum Suchen**: Datei im Browser öffnen (Doppelklick), Fehlermeldung aus Thonny einfügen – die passende Lösung steht oben |
| **[docs/OLED.md](docs/OLED.md)** | **OLEDs**: Text, Emojis (mit Bild aller Namen), Lauftext, zwei OLEDs nebeneinander anschließen |
| **[docs/HARDWARE.md](docs/HARDWARE.md)** | Verkabelung, Einschränkungen, Hardware-Checkliste |
| **[docs/SCHALTPLAN.md](docs/SCHALTPLAN.md)** | **Schaltplan-Maker** (`schaltplan/Schaltplan-Maker.html`): Aufbau im Browser zeichnen, Fehler prüfen, passenden Code erzeugen |
| **[docs/CODE.md](docs/CODE.md)** | Wie der gesamte Code aufgebaut ist und funktioniert |
| **[docs/VERGLEICH.md](docs/VERGLEICH.md)** | Vergleich mit LiquidCrystal_I2C, python_lcd, RPLCD + Umstieg |

### Schnellstart

**Einsteiger:** Die **[Windows-Anleitung mit Thonny](docs/ANLEITUNG.md)** zeigt
jeden Schritt mit Bildern – von der Installation bis zum laufenden Menü,
ganz ohne Befehle.

**Mit Befehlen** (Windows-Eingabeaufforderung, siehe
[ANLEITUNG_CMD.md](docs/ANLEITUNG_CMD.md)):

```bat
python -m pip install esptool mpremote
tools\install_windows.bat COM3
python -m mpremote connect COM3 run examples\einfach\01_hallo_welt.py
```
MicroPython muss dafür bereits auf dem ESP32 sein.

Ohne ESP32 am PC ausprobieren (Bedienung mit w/a/s/d und Enter):
```
python tools/simulator.py examples/einfach/04_menue.py
```
Unter Windows noch einfacher: die eigene `.py`-Datei mit der Maus auf
`tools\simulator_windows.bat` ziehen – das geht auch nur mit Thonny. Unter dem
LCD zeigt der Simulator, ob eine LED (`Pin(…, Pin.OUT)`) an ist und welcher Ton läuft.

**Simulator im Browser:** `simulator.html` herunterladen und in Chrome oder Edge
öffnen. Dort verbindest du LED, Taster, LCD, OLED, Piezo, Poti und Uhr selbst mit
den Pins des ESP32 (anklicken oder Pin auswählen), lädst deinen Code hoch
(„Datei öffnen“) und drückst ▶ Start. Taster drückst du mit der Maus oder mit
einer Taste auf der Tastatur. Die Seite holt sich bei jedem Öffnen die neueste
Bibliothek von GitHub (ohne Internet nimmt sie die eingebaute Kopie). Beim ersten
Mal lädt sie Python (ca. 12 MB). Die Zeiten sind nicht ganz so genau wie auf dem
echten ESP32.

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
- **Robust:** I²C-Störungen werden automatisch wiederholt, `reinit()` stellt
  das LCD nach einem Spannungseinbruch wieder her, andere Adapter-Belegungen
  über `pin_map`.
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
Untermenüs mit automatischem **Zurück**, deaktivierbare Einträge,
Status rechts (AN/AUS), Symbole und Ereignisse.

Werte direkt im Menü ändern und Energie sparen:
```python
menu.add_toggle("WLAN", True)                       # OK / ← / → schaltet
menu.add_list("MODUS", ["AUTO", "MANUELL", "AUS"])  # ← / → blättert
menu.add_range("HELL", 50, 0, 100, step=10, unit="%")
lcdlib.set_idle(30)          # nach 30 s Licht aus, erster Tastendruck weckt
```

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
Listen aus `lcdlib.send_lists()` landen in `listen.csv`, jede Liste als eigene Spalte.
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

## Uhrzeitmodul

```python
from lcdlib import rtc             # DS3231/DS1307/PCF8563 am selben Bus wie das LCD
rtc.seth(14)                       # Stunde stellen
rtc.setm(30)                       # Minute stellen
rtc.sets(0)                        # Sekunde stellen
h = rtc.geth()                     # Stunde lesen
m = rtc.getm()                     # Minute lesen
s = rtc.gets()                     # Sekunde lesen
```

Optional: `rtc.now_str()`, `rtc.set_with_buttons()` (Stellen mit den Tasten),
`rtc.sync_ntp()` (aus dem Internet), automatische Sommerzeit – siehe
[BEFEHLE.md](docs/BEFEHLE.md#14-uhrzeitmodul--from-lcdlib-import-rtc).

---

## Ton

```python
from lcdlib import tone, noTone        # ganz einfach, wie Arduino
LAUTSPRECHER = 4
tone(LAUTSPRECHER, 440, 500)           # 440 Hz, 0,5 Sekunden
tone(LAUTSPRECHER, 440)                # Dauerton …
noTone(LAUTSPRECHER)                   # … aus
```

```python
from lcdlib import sound
sound.init(bclk=14, lrc=13, din=4)     # MAX98357A + Lautsprecher (oder: sound.init(pin=4))
sound.beep()                           # kurzer Piep
sound.effect("ok")                     # eingebaute Töne: sound.effects()
sound.play("C4 E4 G4 C5:2")            # Melodie läuft im Hintergrund weiter
sound.play_wav("/sd/ding.wav")         # WAV von der SD-Karte (nur I2S)
sound.feedback()                       # Klick bei jedem Tastendruck
```

Verkabelung: [docs/HARDWARE.md](docs/HARDWARE.md#ton-lautsprecher) –
**nie einen Lautsprecher direkt an einen GPIO.**

---

## KI-Support (lokal mit Ollama)

Eine Chat-Webseite, die Fragen zur Bibliothek beantwortet – mit einer KI, die
auf dem eigenen PC läuft (kostenlos, ohne Konto). Die KI bekommt zu jeder
Frage die passenden Stellen aus dieser Doku mit.

```
ollama pull gemma3:4b
python support/server.py        # dann http://localhost:8080 öffnen
```

Einrichtung Schritt für Schritt: [`support/README.md`](support/README.md).

## Umstieg von anderen LCD-Bibliotheken

Vorhandener Code läuft weiter – nur der Import ändert sich:

```python
from lcdlib.compat import I2cLcd             # python_lcd (MicroPython)
from lcdlib.compat import LiquidCrystal_I2C  # Arduino
from lcdlib.compat import CharLCD            # RPLCD (Raspberry Pi)
from lcdlib.compat import Character_LCD_I2C  # Adafruit CircuitPython
```

Gemessen mit `python tools/benchmark.py` (20×4, I²C 100 kHz):

| Szenario | klassisch (jedes Zeichen einzeln + `clear()`) | lcdlib |
|---|---:|---:|
| Messwert-Anzeige, 60 Updates | ≈ 3,7 s Busbelegung | ≈ 0,1 s (≈ 38× schneller) |
| Menü scrollen, 20 Schritte | ≈ 1,0 s | ≈ 0,1 s (≈ 11×) |
| Uhr, 60 Sekunden | ≈ 0,6 s | ≈ 0,1 s (≈ 6×) |

Details: [docs/VERGLEICH.md](docs/VERGLEICH.md)

---

## Beispiele

Rund 20 fertige Programme je Stufe – zum Ausprobieren und als **Vorlage** für
eigene Projekte (Pins oben im Programm anpassen). Jedes Beispiel wird in den
automatischen Tests wirklich ausgeführt (mit simulierten Tasten, Sensoren und Uhr).
Pins wie überall: LCD/Uhr/OLED an SDA 21 · SCL 22, Tasten ↑32 ↓33 ←25 →26 OK 27,
Piezo/Lautsprecher an 4, LED an 16, Poti/Sensor an 34.

**`examples/einfach/`** – zum Anfangen (meist nur ein Bauteil):

| Datei | Inhalt |
|---|---|
| `00_i2c_scanner.py` | LCD-Adresse finden |
| `01_hallo_welt.py` | Erster Test |
| `02_lcd_befehle.py` | Alle normalen LCD-Befehle |
| `03_tasten.py` | Tasten direkt abfragen |
| `04_menue.py` | Menü, Untermenüs, Seiten-Modus |
| `06_zahlen.py` | Zahlentastatur, PIN |
| `18_uhr_einfach.py` | Uhrzeitmodul mit `seth`/`geth` … ganz einfach |
| `19_ton_ohne_lcd.py` | Töne und Melodie – ganz ohne LCD |
| `ton/1_piep.py` … `ton/7_klingel.py` | **Ton ganz einfach, ohne LCD:** Piep, an/aus, tief/hoch, Tonleiter, Sirene, Melodie, Klingel mit Taster – nur `tone()` und `noTone()` |
| `20_abspann.py` | Text läuft von unten nach oben (`credits`) |
| `21_reaktionstest.py` | Kleiner Reaktionstest mit LED, Frühstart und Bestzeit |
| `22_oled_text.py` … `24_oled_lauftext.py` | OLED: Text, Emojis, Lauftext |
| `26_uhrzeit_konsole.py` | Uhrzeit vom Uhrzeitmodul in der Konsole (ohne LCD) |
| `27_taster_konsole.py` | Taster abfragen, Anzeige in der Konsole |
| `28_led_blinken.py` | LED blinken lassen |
| `29_piezo_piep.py` | Piezo: piepen, Alarm, Melodie – ohne Verzögerung |
| `30_lcd_zaehler.py` | Auf dem LCD zählen |
| `31_poti_konsole.py` | Drehregler (Poti) lesen |
| `32_uhr_lcd.py` | Datum und Uhrzeit auf dem LCD |

**`examples/mittel/`** – zwei, drei Bauteile zusammen:

| Datei | Inhalt |
|---|---|
| `40_taster_ton_lcd.py` | Mini-Klavier: Taste halten = Ton, LCD zeigt die Note |
| `41_uhr_umschalten.py` | Uhr mit drei Ansichten (Uhrzeit, Datum, Temperatur) |
| `42_wecker.py` | Weckzeit mit den Tasten stellen, Piezo weckt |
| `43_stoppuhr.py` | Stoppuhr mit Zehntelsekunden |
| `44_kuechentimer.py` | Küchentimer mit Balken und Melodie |
| `45_besucherzaehler.py` | Zähler, jeder Besuch mit Uhrzeit gespeichert (Excel) |
| `46_wuerfel.py` | Würfel mit Augen auf dem LCD und Klackern |
| `47_quiz.py` | Quiz mit Auswahl-Antworten und Punkten |
| `48_zahlenschloss.py` | PIN-Schloss: LED/Relais, Sperre nach 3 Fehlern |
| `49_menue_steuerung.py` | Menü steuert LED-Helligkeit und Piezo |
| `50_thermometer.py` | Temperatur mit Min/Max (Sensor im DS3231) |
| `51_poti_ton.py` | Poti als Tonregler mit Balken |
| `52_ampel.py` | Fußgängerampel mit drei LEDs und Taster |
| `53_oled_uhr.py` | Große Uhr auf dem OLED |
| `54_oled_gesicht.py` | Gesicht auf dem OLED mit den Tasten steuern |
| `55_metronom.py` | Metronom, Tempo mit ↑/↓ |
| `56_messwerte_liste.py` | 10 Messwerte speichern und auswerten |
| `57_lauftext.py` | Eigenen Text eintippen, als Lauftext zeigen |
| `58_jukebox.py` | Lieder im Menü auswählen |
| `59_nachtlicht.py` | Lichtsensor schaltet LED, Schwelle einstellbar |

**`examples/schwer/`** – für mehr:

| Datei | Inhalt |
|---|---|
| `05_tastatur.py` | Buchstabentastatur |
| `07_formular.py` | Formular mit mehreren Feldern |
| `08_seiten.py` | Seiten und Navigation |
| `09_widgets.py` | Dialoge, Fortschritt, Status, Lauftext |
| `10_eigene_zeichen.py` | Eigene Zeichen und Symbole |
| `11_wlan_transfer.py` | Messwerte per WLAN zum PC |
| `12_sd_karte.py` | SD-Karte, CSV, Dateiauswahl |
| `13_komplett_app.py` | Komplette Messstation |
| `14_umstieg_andere_bibliotheken.py` | python_lcd-, Arduino- und RPLCD-Befehle |
| `15_einstellungen.py` | Werte direkt im Menü, Energiesparmodus |
| `16_ton.py` | Piep, Melodien, eingebaute Töne, WAV, Tastenklicks |
| `17_uhr.py` | Uhrzeitmodul: Uhr anzeigen und stellen, Temperatur |
| `25_oled_stimmung.py` | Reaktionstest mit LCD-Menü und zwei OLEDs als Gesicht |
| `60_wecker_komplett.py` | Wecker mit Menü, Schlummern, Weckzeit bleibt gespeichert |
| `61_merkspiel.py` | Merkspiel: Töne und Pfeile nachdrücken, Rekord |
| `62_datenlogger.py` | Messwerte mit Datum/Uhrzeit als CSV auf die SD-Karte |
| `63_haustier.py` | Kleines Haustier: füttern, spielen, schlafen (OLED + LCD) |
| `64_rundenzeiten.py` | Rundenzeiten stoppen, beste Runde gespeichert |
| `65_zahlenraten.py` | Zahlenraten mit drei Stufen und Rekord |
| `66_lerntimer.py` | Lern-Timer: Lernen und Pause im Wechsel |

## Aufbau des Repositorys

```
lcdlib/
├── __init__.py        öffentliche API (alle Befehle)
├── state.py           gemeinsames LCD / Tasten / Navigator
├── compat.py          I2cLcd, LiquidCrystal_I2C, CharLCD, Character_LCD_I2C
├── core/              config, i2c, driver (HD44780), charset, glyphs, renderer, lcd, errors
├── input/             buttons (5 Tasten), cursor (Raster-Cursor)
├── menus/             screen (Navigator), menu, keyboard, form, pages
├── ui/                widgets (Dialoge, Fortschritt, Status, Timer …)
├── utils/             text, timing
├── transfer/          wifi, client (WLAN-Übertragung)
├── sd/                manager, files, csv, ui, config
├── rtc/               calendar, chips (DS3231/DS1307/PCF8563), ui (Uhr stellen)
└── sound/             notes (Melodien), player (PWM/I2S), wav
pc/                    receiver.py, receiver_config.json, send_test.py
support/               KI-Support-Webseite (server.py, index.html, wissen.md)
examples/              Beispielprogramme: einfach/, mittel/ und schwer/
docs/                  ANLEITUNG, ANLEITUNG_CMD, SKIZZEN, BEFEHLE, FEHLER, HARDWARE, CODE, VERGLEICH
tests/                 automatische Tests (pytest) mit LCD-Emulator
simulator.html         Simulator im Browser (erzeugt von tools/web_simulator.py)
tools/                 simulator, fake_machine (Emulator), fake_network, benchmark, skizzen, anleitung_bilder, fehler_doku,
                       build_mpy, install_windows.bat, install.sh
```

## Entwicklung und Tests

```
pip install pytest pytest-cov mpy-cross
python -m pytest tests                       # 225 Tests mit HD44780-Emulator
python -m pytest tests --cov=lcdlib          # Testabdeckung (ca. 89 %)
python tools/build_mpy.py                    # MicroPython-Kompilierung prüfen
python tools/benchmark.py                    # Geschwindigkeitsvergleich
```

**Teststand:** Alles ist am PC mit einem Emulator getestet, der die echten
I²C-Bytes wie ein LCD auswertet. Ein Test auf echter Hardware (LCD, Tasten,
SD-Karte, WLAN) steht noch aus. Die Checkliste dafür steht in
[docs/HARDWARE.md](docs/HARDWARE.md).
