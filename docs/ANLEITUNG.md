# Anleitung: Von null bis zum laufenden LCD-Menü

Diese Anleitung führt Schritt für Schritt durch alles: Programme am PC
installieren, MicroPython auf den ESP32 bringen, die Bibliothek kopieren,
Programme starten und Fehler finden. Alle Befehle sind für die
**Windows-Eingabeaufforderung (CMD)** geschrieben. Für Linux/macOS stehen
die Abweichungen jeweils darunter.

**Inhalt**
1. [Was wird gebraucht?](#1-was-wird-gebraucht)
2. [Python am PC installieren](#2-python-am-pc-installieren)
3. [Repository herunterladen](#3-repository-herunterladen)
4. [Werkzeuge installieren (esptool, mpremote)](#4-werkzeuge-installieren)
5. [COM-Port des ESP32 finden](#5-com-port-des-esp32-finden)
6. [MicroPython auf den ESP32 flashen](#6-micropython-auf-den-esp32-flashen)
7. [lcdlib auf den ESP32 kopieren](#7-lcdlib-auf-den-esp32-kopieren)
8. [Erstes Programm starten](#8-erstes-programm-starten)
9. [Eigenes Programm als Autostart (main.py)](#9-eigenes-programm-als-autostart)
10. [Alle mpremote-Befehle auf einen Blick](#10-alle-mpremote-befehle)
11. [Alle Import-Befehle](#11-alle-import-befehle)
12. [WLAN-Empfänger am PC (Excel)](#12-wlan-empfänger-am-pc)
13. [Ohne ESP32 testen (Simulator, Tests)](#13-ohne-esp32-testen)
14. [Alternative: Thonny statt CMD](#14-alternative-thonny)
15. [Fehlersuche](#15-fehlersuche)

---

## 1. Was wird gebraucht?

| Teil | Hinweis |
|---|---|
| ESP32-Board (z. B. ESP32-DevKitC, NodeMCU-32S) | mit USB-Kabel (Datenkabel, kein reines Ladekabel!) |
| LCD 16×2 oder 20×4 mit I²C-Adapter (PCF8574) | Adresse meist 0x27 oder 0x3F |
| 5 Taster | ↑ ↓ ← → OK, jeweils zwischen GPIO und GND |
| optional: SD-Kartenmodul (SPI) | FAT32-Karte |
| PC mit Windows, Linux oder macOS | |

Verkabelung: siehe **[HARDWARE.md](HARDWARE.md)**.

---

## 2. Python am PC installieren

1. Python 3 von https://www.python.org/downloads/ herunterladen.
2. Beim Installieren unbedingt **„Add python.exe to PATH“** anhaken.
3. CMD öffnen (Windows-Taste, `cmd` eingeben, Enter) und prüfen:

```bat
python --version
python -m pip --version
```

Es sollte z. B. `Python 3.12.x` erscheinen.
Kommt „Python wurde nicht gefunden“, Python erneut installieren und den
PATH-Haken setzen – oder statt `python` den Befehl `py` verwenden.

> Linux/macOS: meistens `python3` statt `python`.

---

## 3. Repository herunterladen

**Variante A – mit Git:**
```bat
cd %USERPROFILE%\Documents
git clone https://github.com/k30091355-sudo/Full-Reax.-Test-Bibliothek-ESP32.git
cd Full-Reax.-Test-Bibliothek-ESP32
```

**Variante B – ohne Git:** Auf GitHub „Code → Download ZIP“, entpacken und
in der CMD in den Ordner wechseln:
```bat
cd %USERPROFILE%\Downloads\Full-Reax.-Test-Bibliothek-ESP32-main
```

Alle weiteren Befehle werden **in diesem Hauptordner** ausgeführt
(dort, wo die Ordner `lcdlib`, `examples`, `pc` liegen). Prüfen mit:
```bat
dir
```

---

## 4. Werkzeuge installieren

```bat
python -m pip install --upgrade pip
python -m pip install esptool mpremote
```

| Werkzeug | Wofür |
|---|---|
| `esptool` | MicroPython-Firmware auf den ESP32 schreiben (nur einmal nötig) |
| `mpremote` | Dateien kopieren, Programme starten, REPL (MicroPython-Konsole) |

Optional für Entwickler:
```bat
python -m pip install pytest mpy-cross
```

---

## 5. COM-Port des ESP32 finden

ESP32 per USB anschließen, dann:
```bat
python -m mpremote connect list
```
Beispielausgabe:
```
COM3 0001 10c4:ea60 Silicon Labs CP210x USB to UART Bridge
```
Hier ist der Port also **COM3**. Alternativ im Geräte-Manager unter
„Anschlüsse (COM & LPT)“ nachsehen.

Kein Port sichtbar? USB-Treiber installieren:
- Chip **CP210x** → „Silicon Labs CP210x VCP Driver“
- Chip **CH340/CH341** → „WCH CH340 Driver“
- Anderes USB-Kabel probieren (viele Kabel können nur laden).

> Linux: Port heißt z. B. `/dev/ttyUSB0`, Rechte mit
> `sudo usermod -a -G dialout $USER` (danach neu anmelden).
> macOS: `/dev/cu.usbserial-…` oder `/dev/cu.SLAB_USBtoUART`.

---

## 6. MicroPython auf den ESP32 flashen

Das ist nur **einmal** nötig (oder wenn man MicroPython aktualisieren will).

1. Firmware herunterladen: https://micropython.org/download/ESP32_GENERIC/
   → aktuelle `.bin`-Datei (z. B. `ESP32_GENERIC-20xxxxxx-v1.xx.x.bin`) in
   den Hauptordner legen.
2. Flash löschen (Port anpassen):
   ```bat
   python -m esptool --chip esp32 --port COM3 erase_flash
   ```
3. Firmware schreiben:
   ```bat
   python -m esptool --chip esp32 --port COM3 --baud 460800 write_flash -z 0x1000 ESP32_GENERIC-20xxxxxx-v1.xx.x.bin
   ```
4. Prüfen – die MicroPython-Konsole (REPL) öffnen:
   ```bat
   python -m mpremote connect COM3 repl
   ```
   Es erscheint `>>>`. Test: `print("Hallo")`. Beenden mit **Strg + ]**
   (bzw. **Strg + X**).

Hinweise:
- Bleibt esptool bei „Connecting…“ hängen: **BOOT-Taste** auf dem Board
  gedrückt halten, bis das Schreiben beginnt.
- Neuere esptool-Versionen schreiben die Befehle auch mit Bindestrich
  (`erase-flash`, `write-flash`); beide Schreibweisen funktionieren.
- Für **ESP32-S3/C3** andere Firmware wählen und `--chip esp32s3` bzw.
  `esp32c3` sowie Adresse `0x0` verwenden.

---

## 7. lcdlib auf den ESP32 kopieren

**Am einfachsten – mit dem Installationsskript:**
```bat
tools\install_windows.bat COM3
```
> Linux/macOS: `sh tools/install.sh /dev/ttyUSB0`

**Oder von Hand:**
```bat
python -m mpremote connect COM3 cp -r lcdlib :
```
Danach liegt auf dem ESP32 der Ordner `/lcdlib`.

**Kompilierte Version (weniger RAM, schnellerer Start – empfohlen):**
```bat
python -m pip install mpy-cross
python tools\build_mpy.py
python -m mpremote connect COM3 cp -r build\lcdlib :
```
bzw. `tools\install_windows.bat COM3 mpy`.

**Direkt von GitHub (mip):**
```bat
python -m mpremote connect COM3 mip install github:k30091355-sudo/Full-Reax.-Test-Bibliothek-ESP32
```
Damit landet die Bibliothek in `/lib/lcdlib` (wird genauso importiert).

Prüfen, ob alles da ist:
```bat
python -m mpremote connect COM3 ls :lcdlib
```

> Wenn nur **ein** ESP32 angeschlossen ist, kann `connect COM3` überall
> weggelassen werden: `python -m mpremote cp -r lcdlib :`

---

## 8. Erstes Programm starten

1. **LCD-Adresse finden:**
   ```bat
   python -m mpremote connect COM3 run examples\00_i2c_scanner.py
   ```
   Ausgabe z. B. `0x27   PCF8574 (LCD-Adapter, Standard)`.
2. **Hallo Welt:**
   ```bat
   python -m mpremote connect COM3 run examples\01_hallo_welt.py
   ```
   Auf dem LCD steht „LCD FUNKTIONIERT“.
3. **Menü mit Tasten:**
   ```bat
   python -m mpremote connect COM3 run examples\04_menue.py
   ```
   Abbrechen mit **Strg + C**.

`mpremote run` startet ein Programm **vom PC aus**, ohne es auf den ESP32
zu kopieren – ideal zum Ausprobieren. Pins und Adresse stehen in jedem
Beispiel ganz oben und können angepasst werden.

---

## 9. Eigenes Programm als Autostart

Der ESP32 startet nach dem Einschalten automatisch die Datei `main.py`.

`main.py` im Hauptordner anlegen, z. B.:
```python
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("HALLO", lambda: lcdlib.message("HALLO!"))
menu.add("NAME", lambda: lcdlib.message(lcdlib.input_text("NAME") or "-"))
menu.run()
```
Kopieren und neu starten:
```bat
python -m mpremote connect COM3 cp main.py :main.py
python -m mpremote connect COM3 reset
```
Autostart wieder entfernen:
```bat
python -m mpremote connect COM3 rm :main.py
```

---

## 10. Alle mpremote-Befehle

| Befehl (CMD) | Wirkung |
|---|---|
| `python -m mpremote connect list` | angeschlossene Boards anzeigen |
| `python -m mpremote connect COM3 repl` | MicroPython-Konsole (Strg + ] beendet) |
| `python -m mpremote connect COM3 run datei.py` | Datei vom PC aus starten |
| `python -m mpremote connect COM3 cp -r lcdlib :` | Ordner auf den ESP32 kopieren |
| `python -m mpremote connect COM3 cp main.py :main.py` | Datei auf den ESP32 kopieren |
| `python -m mpremote connect COM3 cp :messung.csv .` | Datei vom ESP32 zum PC holen |
| `python -m mpremote connect COM3 ls` | Dateien auf dem ESP32 anzeigen |
| `python -m mpremote connect COM3 ls :lcdlib` | Inhalt eines Ordners |
| `python -m mpremote connect COM3 rm :main.py` | Datei löschen |
| `python -m mpremote connect COM3 rm -r :lcdlib` | Ordner löschen (neuere mpremote-Versionen) |
| `python -m mpremote connect COM3 mkdir :daten` | Ordner anlegen |
| `python -m mpremote connect COM3 df` | freier Speicher |
| `python -m mpremote connect COM3 reset` | ESP32 neu starten |
| `python -m mpremote connect COM3 exec "import lcdlib; print(lcdlib.__version__)"` | einen Befehl ausführen |
| `python -m mpremote connect COM3 mip install github:k30091355-sudo/Full-Reax.-Test-Bibliothek-ESP32` | Bibliothek von GitHub installieren |

Befehle lassen sich verketten, z. B. kopieren und sofort starten:
```bat
python -m mpremote connect COM3 cp -r lcdlib : + run examples\04_menue.py
```

---

## 11. Alle Import-Befehle

```python
# --- Grundlage: fast alles steckt direkt in lcdlib --------------------------
import lcdlib                                   # LCD, Tasten, Menüs, Tastaturen, Widgets
from lcdlib import Menu, Form, Page             # einzelne Teile direkt holen
from lcdlib import Keyboard, NumberKeyboard     # Tastaturen als Objekte
from lcdlib import Progress, Loading, Timer, ScrollText
from lcdlib import Screen                       # eigene Bildschirme bauen
from lcdlib import LCDError                     # Fehler abfangen: except LCDError
from lcdlib import EXIT                         # aus Menüs zurückgeben = beenden
from lcdlib import PRESS, RELEASE, HOLD, REPEAT # Ereignisarten der Tasten

# --- Zusatzmodule ---------------------------------------------------------
import lcdlib.transfer as transfer              # WLAN + Senden an den PC
from lcdlib import transfer                     # gleichwertig
from lcdlib import sd                           # SD-Karte, Dateien, CSV

# --- Umstieg von anderen Bibliotheken -------------------------------------
from lcdlib.compat import I2cLcd                # wie python_lcd
from lcdlib.compat import LiquidCrystal_I2C     # wie Arduino LiquidCrystal_I2C
from lcdlib.compat import CharLCD               # wie RPLCD (Raspberry Pi)
from lcdlib.compat import Character_LCD_I2C     # wie Adafruit CircuitPython

# --- Fortgeschritten (normalerweise nicht nötig) ---------------------------
from lcdlib.core.lcd import LCD                 # LCD-Objekt direkt
from lcdlib.core.driver import HD44780          # nackter HD44780-Treiber
from lcdlib.core import glyphs                  # eingebaute Symbole/Zeichen
from lcdlib.core.i2c import scan, find_lcd      # I²C-Bus durchsuchen
from lcdlib.utils.text import truncate, center  # Text-Hilfen
from lcdlib.utils.timing import ticks_ms, date_str, time_str
```

Warum steckt (fast) alles in `lcdlib`? So reicht **ein** Import. Die großen
Teile (Menüs, Tastaturen, SD, WLAN) werden trotzdem erst geladen, wenn man
sie das erste Mal benutzt – das spart RAM.

Die vollständige Befehlsliste steht in **[BEFEHLE.md](BEFEHLE.md)**,
Code-Beispiele mit Bildschirm-Skizzen in **[SKIZZEN.md](SKIZZEN.md)**.

---

## 12. WLAN-Empfänger am PC

1. Am PC (keine Zusatzpakete nötig):
   ```bat
   cd pc
   python receiver.py
   ```
   Ausgabe z. B.:
   ```
   Empfänger läuft. Port 5000  Datei: C:\...\pc\messdaten.csv
   Im ESP32-Programm verwenden:  ip="192.168.178.50", port=5000
   Warte auf Daten ... (Beenden mit Strg+C)
   ```
2. Diese IP im ESP32-Programm eintragen (`examples\11_wlan_transfer.py`):
   ```python
   transfer.configure(ip="192.168.178.50", port=5000)
   ```
3. ESP32-Programm starten:
   ```bat
   cd ..
   python -m mpremote connect COM3 run examples\11_wlan_transfer.py
   ```
4. `pc\messdaten.csv` mit Excel öffnen (Trennzeichen `;`, Dezimalkomma).

Weitere Optionen:
```bat
python receiver.py --port 5001 --file versuch1.csv
python receiver.py --columns "Datum,Uhrzeit,Temperatur,Luftfeuchtigkeit"
python receiver.py --config receiver_config.json
python receiver.py --add-new-columns
python send_test.py --count 5          (Testdaten ohne ESP32, zweites CMD-Fenster)
```
Fragt die **Windows-Firewall** beim ersten Start nach: „Zugriff zulassen“
für private Netzwerke anklicken.

---

## 13. Ohne ESP32 testen

**Simulator** – das LCD erscheint im CMD-Fenster, die Tasten sind
w/a/s/d (oder Pfeiltasten) und Enter, Beenden mit q:
```bat
python tools\simulator.py examples\04_menue.py
python tools\simulator.py examples\05_tastatur.py --size 16x2
python tools\simulator.py main.py
```

**Automatische Tests** (180 Stück, mit LCD-Emulator):
```bat
python -m pip install pytest
python -m pytest tests
python -m pytest tests -k menu          (nur Menü-Tests)
```

**Geschwindigkeitsvergleich** mit der klassischen Methode anderer
Bibliotheken:
```bat
python tools\benchmark.py
```

**MicroPython-Kompilierung prüfen:**
```bat
python -m pip install mpy-cross
python tools\build_mpy.py
```

---

## 14. Alternative: Thonny

Wer lieber eine grafische Oberfläche nutzt:
1. Thonny installieren: https://thonny.org
2. „Werkzeuge → Optionen → Interpreter“: **MicroPython (ESP32)** und den
   COM-Port wählen. Dort lässt sich auch MicroPython flashen
   („MicroPython installieren oder aktualisieren“).
3. Links in der Dateiansicht den Ordner `lcdlib` rechtsklicken →
   **„Hochladen nach /“**.
4. Ein Beispiel öffnen und mit **F5** starten.

Wichtig: Thonny und mpremote nicht gleichzeitig verwenden – der COM-Port
kann nur von einem Programm benutzt werden.

---

## 15. Fehlersuche

| Problem | Lösung |
|---|---|
| `could not open port 'COM3'` / „Zugriff verweigert“ | Port ist belegt: Thonny, Arduino-IDE, zweites CMD-Fenster mit REPL schließen |
| `no device found` | USB-Kabel/Treiber prüfen, `connect list` |
| `ImportError: no module named 'lcdlib'` | Bibliothek nicht kopiert → Schritt 7; mit `ls` prüfen |
| `LCD ERROR: ... Keine I2C-Geräte am Bus` | SDA/SCL vertauscht? GND verbunden? Pins in `init()` richtig? |
| `LCD ERROR: Adresse 0x27 nicht gefunden. Gefunden: 0x3F` | Adresse aus `00_i2c_scanner.py` übernehmen: `init(address=0x3F)` |
| LCD leuchtet, zeigt aber nichts | Kontrast-Poti am Adapter drehen; LCD mit 5 V versorgen |
| Nur schwarze Kästchen in Zeile 1 | LCD wird nicht initialisiert → Verkabelung/Adresse prüfen |
| Wirre Zeichen / Beleuchtung falsch | Adapter anders verdrahtet → `init(pin_map="ALT")` oder `backlight_active_low=True` |
| Ä/Ö/Ü falsch, ä/ö/ü richtig | normal bei 8 belegten Sonderzeichen; ROM prüfen: `init(rom="A02")` |
| Tasten reagieren nicht | `lcdlib.buttons(...)` aufgerufen? Taste gegen GND? In eigenen Schleifen `lcdlib.update()` aufrufen |
| Taste löst doppelt aus | `lcdlib.set_debounce(50)` erhöhen |
| `MemoryError` | kompilierte Version verwenden (Schritt 7, `.mpy`) |
| `LCD ERROR: Keine Antwort vom LCD` mitten im Betrieb | Wackelkontakt/zu lange Kabel; `init(i2c_freq=100000)` (langsamer) |
| Empfänger bekommt nichts | gleiches WLAN? IP richtig? Firewall erlaubt? `python send_test.py` testen |
| `Keine SD-Karte gefunden` | Pins prüfen, Karte FAT32, Modul mit 5 V wenn es einen Regler hat |
| `SD-Karte ist voll` / `Datei ... nicht gefunden` | lcdlib übersetzt die rohen `OSError`-Nummern in verständliche Sätze |
| `FALSCHES PASSWORT` / `WLAN NICHT GEFUNDEN` | erscheint sofort (nicht erst nach dem Timeout): Name/Passwort prüfen, 2,4-GHz-WLAN? |
| `Tastatur-Layout ist breiter als das LCD` | eigenes Layout kürzer machen; auf 8×2 nutzt lcdlib automatisch ein 8-Spalten-Layout |

Fehlermeldungen von lcdlib beginnen immer mit `LCD ERROR:` und sagen, was
zu tun ist. Wer lieber eine Ausnahme statt einer Bildschirmmeldung möchte:
`lcdlib.init(..., errors="raise")`.
