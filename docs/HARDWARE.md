# Hardware, Installation und Einschränkungen

## Verkabelung

### LCD mit I²C-Adapter (PCF8574)

| LCD-Adapter | ESP32 |
|---|---|
| GND | GND |
| VCC | 5V (VIN) – die meisten LCDs brauchen 5 V für einen guten Kontrast |
| SDA | GPIO 21 (frei wählbar) |
| SCL | GPIO 22 (frei wählbar) |

Hinweise:
- Der PCF8574-Adapter hat meist eigene Pull-up-Widerstände nach 5 V. Der
  ESP32 verträgt das in der Praxis fast immer; sicherer ist ein
  I²C-Pegelwandler.
- **Kein Text sichtbar?** Am blauen Poti auf dem Adapter den Kontrast drehen.
- Adresse unbekannt? `examples/einfach/00_i2c_scanner.py` ausführen. Üblich sind
  `0x27` (PCF8574) und `0x3F` (PCF8574A).
- **Zwei oder mehr LCDs?** Alle dürfen an dieselben SDA/SCL-Pins, brauchen
  aber **verschiedene Adressen**. Dafür auf einem Adapter eine der
  Lötbrücken A0–A2 zulöten (z. B. 0x27 → 0x26), dann:
  `lcd2 = lcdlib.add_lcd(16, 2, address=0x26)` und `lcdlib.use(lcd2)`.
- **Wirre Zeichen oder Licht verkehrt?** Manche Adapter sind anders
  verdrahtet: `lcdlib.init(..., pin_map="ALT")`, eigene Belegung als Dict
  `pin_map={"rs": 0, "rw": 1, "en": 2, "bl": 3, "d4": 4, "d5": 5, "d6": 6, "d7": 7}`
  oder `backlight_active_low=True`.
- **Lange Kabel / Störungen:** `i2c_freq=100000` (Standard) beibehalten;
  lcdlib wiederholt gestörte Übertragungen automatisch (`i2c_retries`).

### Fünf Tasten

Jede Taste zwischen GPIO und **GND** (der interne Pull-up wird eingeschaltet):

| Taste | Beispiel-GPIO |
|---|---|
| ↑ HOCH | 32 |
| ↓ RUNTER | 33 |
| ← LINKS | 25 |
| → RECHTS | 26 |
| OK | 27 |

- **GPIO 34–39** sind nur Eingänge **ohne** internen Pull-up → externen
  10-kΩ-Widerstand nach 3,3 V verwenden.
- Tasten gegen 3,3 V: `lcdlib.buttons(..., pull="down")`.
- Nicht verwenden: GPIO 6–11 (Flash), vorsichtig mit 0, 2, 12, 15 (Boot-Pins).

### SD-Kartenmodul (SPI)

| SD-Modul | ESP32 |
|---|---|
| CS | GPIO 5 |
| SCK | GPIO 18 |
| MOSI | GPIO 23 |
| MISO | GPIO 19 |
| VCC | 5V (Module mit Regler) oder 3V3 |
| GND | GND |

Karte mit **FAT32** formatieren (max. 32 GB empfohlen).

### Uhrzeitmodul (RTC)

Ein Uhrzeitmodul läuft mit seiner Knopfzelle weiter, auch wenn der ESP32 aus
ist. Es hängt **an denselben zwei Leitungen wie das LCD** (I²C-Bus) – einfach
parallel anschließen.

| Uhrzeitmodul | Kleines DS3231-Modul („for Pi“) | ESP32 |
|---|---|---|
| VCC | **+** | 3V3 |
| GND | **−** | GND |
| SDA | **D** | GPIO 21 (wie LCD-SDA) |
| SCL | **C** | GPIO 22 (wie LCD-SCL) |
| SQW, 32K | **NC** | frei lassen |

| Modul | Adresse | Genauigkeit | Besonderheit |
|---|---|---|---|
| **DS3231** (empfohlen) | 0x68 | ca. 1 Minute pro Jahr | Temperatursensor |
| DS1307 | 0x68 | einige Sekunden pro Tag | braucht 5 V – siehe Hinweis unten |
| PCF8563 | 0x51 | einige Sekunden pro Tag | sehr sparsam |

`lcdlib.scan_i2c()` zeigt das LCD (z. B. 0x27) und das Uhrzeitmodul (0x68
oder 0x51). Viele DS3231-Module haben zusätzlich einen Speicherchip auf 0x57 –
das ist normal.

> **Achtung bei manchen DS3231-Modulen (ZS-042):** Sie haben eine
> Ladeschaltung für einen Akku (LIR2032). Mit einer normalen Knopfzelle
> CR2032 darf sie nicht laden – dann den Widerstand bzw. die Diode der
> Ladeschaltung entfernen oder einen LIR2032-Akku einsetzen.

> **DS1307:** Er braucht 5 V an VCC. Viele DS1307-Module ziehen dann auch
> SDA/SCL auf 5 V – die Pins des ESP32 sind aber nur für 3,3 V gedacht.
> Deshalb lieber einen DS3231 nehmen (läuft mit 3,3 V und ist genauer).

```python
from lcdlib import rtc
rtc.init()
```

### OLED (SSD1306 / SH1106)

| OLED | ESP32 |
|---|---|
| GND | GND |
| VCC | 3V3 |
| SCL | GPIO 22 (wie das LCD) |
| SDA | GPIO 21 (wie das LCD) |

Adresse `0x3C`. **Zwei OLEDs** nebeneinander: eins auf `0x3D` umlöten oder
an eigene Pins (`oled.init(sda2=18, scl2=19)`). Alles dazu in
[OLED.md](OLED.md#verkabelung).

### Ton (Lautsprecher)

> **Nie einen Lautsprecher direkt an einen GPIO anschließen!** Ein
> Lautsprecher (4–8 Ω) zieht viel zu viel Strom und kann den ESP32
> beschädigen. Immer ein Verstärkermodul oder einen Transistor dazwischen.

**Variante B – empfohlen für normale Lautsprecher: I2S-Verstärker MAX98357A**
(guter Klang, Melodien als Sinuston, WAV-Dateien, ca. 3 W an 4 Ω)

| MAX98357A | ESP32 |
|---|---|
| VIN | 5V (VIN) |
| GND | GND |
| BCLK | GPIO 14 |
| LRC | GPIO 13 |
| DIN | GPIO 4 |
| GAIN, SD | frei lassen |
| + / − | Lautsprecher 4–8 Ω |

```python
sound.init(bclk=14, lrc=13, din=4)
```

**Variante A – einfach: PWM über einen kleinen Verstärker oder Transistor**
(Rechteckton, Töne und Melodien, keine WAV-Dateien)

| Bauteil | Anschluss |
|---|---|
| PAM8403-Modul | L-IN ← GPIO 4, GND ← GND, 5V ← 5V, L-OUT +/− → Lautsprecher |
| *oder* Transistor (z. B. BC337 / 2N2222) | GPIO 4 → 1 kΩ → Basis; Emitter → GND; Lautsprecher (8 Ω) mit 33-Ω-Widerstand zwischen 5V und Kollektor; Freilaufdiode 1N4148 parallel zum Lautsprecher |
| *oder* Piezo-Summer (passiv) | + an GPIO 4, − an GND (darf direkt) |

```python
sound.init(pin=4)
```

Freie Pins: Die Ton-Pins 4, 13 und 14 kollidieren nicht mit LCD (21/22),
Tasten (25/26/27/32/33) und SD-Karte (5/18/19/23). `sound.init()` meldet es,
wenn ein Pin schon von Tasten oder dem LCD benutzt wird.

---

## Installation auf dem ESP32

Schritt für Schritt mit Thonny: **[ANLEITUNG.md](ANLEITUNG.md)**. Mit Befehlen: **[ANLEITUNG_CMD.md](ANLEITUNG_CMD.md)**. Kurzfassung:

1. MicroPython auf den ESP32 flashen (https://micropython.org/download/ESP32_GENERIC/).
2. `mpremote` am PC installieren: `pip install mpremote`
3. Bibliothek kopieren (im Hauptordner dieses Repositorys):
   ```
   mpremote cp -r lcdlib :
   ```
4. Ein Beispiel starten:
   ```
   mpremote run examples/einfach/01_hallo_welt.py
   ```
   oder als Autostart kopieren: `mpremote cp examples/einfach/04_menue.py :main.py`

Alternativ direkt von GitHub (benötigt WLAN am ESP32 oder mpremote):
```
mpremote mip install github:k30091355-sudo/Full-Reax.-Test-Bibliothek-ESP32
```

### Weniger RAM verbrauchen (empfohlen für große Programme)

Die Bibliothek lädt Menüs/Tastaturen erst bei Bedarf. Noch sparsamer ist es,
die Dateien vorher zu kompilieren (`.mpy`):
```
pip install mpy-cross
python tools/build_mpy.py          # erzeugt build/lcdlib/*.mpy
mpremote cp -r build/lcdlib :
```

Speicherbedarf (gemessen mit `tools/build_mpy.py`): alle `.mpy`-Dateien
zusammen ca. **75 KB** im Flash. Geladen wird nur, was benutzt wird: ein
reines LCD-Programm braucht ca. 32 KB Bytecode (Kern, Tasten, Hilfen),
Menüs/Tastaturen ca. 19 KB mehr, SD ca. 8 KB, WLAN ca. 3 KB.

### Ohne ESP32 ausprobieren

```
python tools/simulator.py examples/einfach/04_menue.py
python tools/simulator.py examples/schwer/05_tastatur.py --size 16x2
```
Bedienung mit w/a/s/d (oder Pfeiltasten) und Enter.

---

## Technische Einschränkungen (wichtig!)

1. **Markierung / heller Hintergrund:** Ein HD44780-Zeichen-LCD kann keine
   Hintergrundfarbe. Die Bibliothek erzeugt deshalb für die gewählte Taste
   ein **invertiertes eigenes Zeichen** (helle Pixel statt dunkler). Das
   sieht wie ein heller Hintergrund aus. Alternativ: `cursor="blink"`
   (blinkender Block) oder `cursor="underline"`.
2. **Nur 8 eigene Zeichen gleichzeitig:** Ä, Ö, Ü, Rücktaste, Symbole und
   Markierung teilen sich 8 Speicherplätze. Die Bibliothek verteilt sie
   automatisch. Werden mehr gebraucht, erscheinen Ersatzzeichen (z. B. ä
   statt Ä). Mit `create_char()` reservierte Plätze werden nie überschrieben.
3. **Zeichensatz:** Die meisten LCDs haben das ROM **A00**: ä ö ü ß ° sind
   eingebaut, Ä Ö Ü nicht (werden als eigene Zeichen erzeugt). LCDs mit ROM
   **A02**: `init(..., rom="A02")`. Welches ROM verbaut ist, lässt sich
   technisch nicht automatisch auslesen.
4. **Direkte Befehle** (`command()`, `write()`, `autoscroll`,
   `right_to_left`) umgehen den Bildpuffer. Danach `redraw()` aufrufen, um
   wieder zur normalen Anzeige zurückzukehren.
5. **scroll_left/right** verschiebt den Inhalt hardwareseitig. Bei 20×4
   laufen dabei Zeile 1→3 und 2→4 ineinander (Eigenschaft des Controllers).
6. **Tasten** werden abgefragt (Polling), nicht per Interrupt. In eigenen
   Schleifen regelmäßig `lcdlib.update()` oder `lcdlib.button_pressed(...)`
   aufrufen.
7. **Reihenfolge von dict-Werten:** In MicroPython ist die Reihenfolge eines
   `dict` nicht garantiert. Für feste Reihenfolgen (z. B. `status()` oder
   `transfer.send()`) eine Liste von Paaren verwenden:
   `[("Temperatur", 22.5), ("Feuchte", 48)]`.
8. **SD-Karte:** `sd.format()` benötigt eine echte Karte (nicht im
   Ordner-Modus). Vor dem Herausziehen `sd.deinit()` aufrufen.
9. **Ton im Hintergrund** wird beim Abfragen der Tasten weitergespielt
   (Menüs, `lcdlib.update()`, `lcdlib.sleep_ms()`). Während `time.sleep()`
   oder langen Berechnungen stockt eine PWM-Melodie; über I2S klingt der
   Ton noch ca. 0,1 s weiter und setzt dann aus. WAV-Dateien gehen nur
   über I2S. Lautstärke über PWM ist nur grob einstellbar.
10. **Uhrzeitmodul:** Jahre 2000 bis 2099. Die automatische Sommerzeit folgt
   der EU-Regel (Deutschland, Österreich, Schweiz …); für andere Länder
   `rtc.init(summer_time=False)` verwenden. Die Systemuhr des ESP32 wird alle
   10 Minuten nachgestellt – dazwischen kann sie um Sekundenbruchteile
   abweichen.

---

## Teststand

- Alle Module werden automatisch am PC mit einem **HD44780-Emulator**
  getestet, der die echten I²C-Bytes dekodiert (`tools/fake_machine.py`,
  `tests/`). Getestet sind u. a. 16×2, 20×4 und 16×4, Menüs, Tastaturen,
  Formulare, Seiten, Widgets, WLAN-Übertragung (mit echtem `receiver.py`)
  und die SD-Funktionen (im Ordner-Modus und mit simulierter Karte),
  Kompatibilitätsklassen, andere Adapter-Belegungen, I²C-Störungen und
  das WLAN (mit simuliertem `network`-Modul). Abdeckung ca. 89 %.
- Zufallstest mit tausenden zufälligen Befehlen in 6 Displaygrößen
  (8×2 bis 40×2), alle Oberflächen auf allen Größen, Empfänger gegen
  kaputte Daten.
- Alle Dateien werden mit `mpy-cross` (MicroPython-Compiler) geprüft.
- **Noch nicht auf echter Hardware getestet:** echtes LCD am ESP32,
  echte Tasten, SD-Karte über SPI, WLAN des ESP32, Ton (PWM und I2S –
  getestet nur mit simuliertem `PWM`/`I2S`), Uhrzeitmodule (getestet mit
  nachgebauten Registern von DS3231, DS1307 und PCF8563). Bitte die
  Hardwaretests unten durchführen und Probleme melden.

### Hardware-Checkliste

- [ ] `00_i2c_scanner.py` findet das LCD
- [ ] `01_hallo_welt.py`: Text und ÄÖÜ sichtbar (16×2 und 20×4)
- [ ] `02_lcd_befehle.py`: Cursor, Beleuchtung, Scrollen
- [ ] `03_tasten.py`: jede Taste genau einmal, Halten wiederholt
- [ ] `04_menue.py`: Scrollen, Untermenü, Zurück, Seitenmodus
- [ ] `05_tastatur.py`: alle Buchstaben erreichbar, Markierung sichtbar
- [ ] `06_zahlen.py`: Bereichsprüfung, Löschen
- [ ] `07_formular.py`: <-- und --> zwischen den Schritten
- [ ] `11_wlan_transfer.py` + `pc/receiver.py`: CSV öffnet sich in Excel
- [ ] `12_sd_karte.py`: Dateien und CSV auf der Karte
- [ ] `15_einstellungen.py`: Werte im Menü ändern, Licht geht nach 30 s aus, Taste weckt
- [ ] `17_uhr.py`: Modul wird erkannt, Uhr stellen, Zeit läuft nach Aus/Ein weiter
- [ ] `16_ton.py` mit PWM und mit MAX98357A: Töne sauber, Melodie läuft im Menü weiter, Klick bei Tasten, WAV von SD
