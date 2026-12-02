# Anleitung für Windows – Schritt für Schritt

Diese Anleitung ist **nur für Windows 10 und Windows 11** geschrieben.
Sie beginnt bei einem PC, auf dem noch nichts installiert ist, und endet
mit einem LCD-Menü, das du mit Tasten bedienst.

**So liest du die Bilder**

| Zeichen | Bedeutung |
|---|---|
| ![Nummer](bilder/legende_nummer.svg) rote Nummer | Reihenfolge: zuerst 1, dann 2, dann 3 |
| Mauszeiger mit rotem Kreis | **hier klicken** |
| roter Rahmen | darauf kommt es an |
| grüne Schrift im schwarzen Fenster | so soll das Ergebnis aussehen |

Die Bilder sind vereinfachte Zeichnungen. Dein Fenster kann etwas anders
aussehen (z. B. andere Farben oder Windows 10 statt 11) – die Beschriftungen
sind dieselben. Wo in den Bildern `Name` steht, steht bei dir dein
Windows-Benutzername.

**Befehle kopieren statt abtippen:** Einen grauen Befehlskasten auf dieser
Seite mit der Maus markieren, **Strg + C** drücken, im schwarzen Fenster
**Strg + V** (oder Rechtsklick) und dann **Enter** drücken.

---

## Überblick: Zwei Wege – du suchst dir einen aus

| | **Weg 1: Eingabeaufforderung** | **Weg 2: nur Thonny** |
|---|---|---|
| Wie | Befehle in ein schwarzes Fenster tippen (oder kopieren) | alles mit Maus und Fenstern in einem Programm |
| Gut für | wer Befehle kopieren mag; schnelles Kopieren, kompilierte Version | Einsteiger, die lieber klicken; Programme schreiben und sofort testen |
| Was alles geht | alles | alles, was auf dem ESP32 läuft – Menüs, Tastaturen, Formulare, SD, WLAN-Senden |
| Los geht's | [Teil A](#teil-a--pc-vorbereiten) → [B](#teil-b--esp32-vorbereiten) → [C](#teil-c--bibliothek-und-erste-programme) | [Weg 2 – Nur mit Thonny](#weg-2--nur-mit-thonny) |

Beide Wege führen zum selben Ergebnis. **Nicht beide gleichzeitig**
benutzen: Der ESP32 kann immer nur mit einem Programm verbunden sein.

Fertig und willst an einem anderen PC weitermachen? →
**[Auf einem anderen Computer weiterarbeiten](#auf-einem-anderen-computer-weiterarbeiten)**

**Weg 1 im Detail**

| Teil | Schritte | Wie oft? | Dauer |
|---|---|---|---|
| [A – PC vorbereiten](#teil-a--pc-vorbereiten) | 1–8 | einmal | ca. 15 Minuten |
| [B – ESP32 vorbereiten](#teil-b--esp32-vorbereiten) | 9–13 | einmal pro ESP32 | ca. 10 Minuten |
| [C – Bibliothek und erste Programme](#teil-c--bibliothek-und-erste-programme) | 14–18 | immer wieder | wenige Minuten |
| [D – Extras](#teil-d--extras) | WLAN → Excel, Simulator | nach Bedarf | |
| [Nachschlagen](#nachschlagen) | alle Befehle, Imports, Fehlersuche | | |

---

# Weg 1 – mit der Eingabeaufforderung

## Teil A – PC vorbereiten

### Schritt 1: Teile bereitlegen

| Teil | Hinweis |
|---|---|
| PC mit Windows 10 oder 11 | Internetverbindung |
| ESP32-Board (z. B. ESP32-DevKitC, NodeMCU-32S) | |
| USB-Kabel | muss ein **Datenkabel** sein – viele Kabel können nur laden! |
| LCD 16×2 oder 20×4 mit I²C-Adapter (PCF8574) | 4 Anschlüsse: GND, VCC, SDA, SCL |
| 5 Taster | ↑ ↓ ← → OK |
| optional: SD-Kartenmodul | FAT32-Karte |

Wie alles verkabelt wird, steht in **[HARDWARE.md](HARDWARE.md)**. Für
Teil A brauchst du den ESP32 noch nicht.

---

### Schritt 2: Python herunterladen

Python ist ein Programm für den PC. Wir brauchen es für die Werkzeuge, die
Dateien auf den ESP32 schreiben.

1. Im Browser öffnen: **https://www.python.org/downloads/windows/**
2. Unter „Stable Releases“ bei der **obersten** Version auf
   **„Download Windows installer (64-bit)“** klicken.

![Python-Installer auf python.org auswählen](bilder/02_python_download.svg)

Die Datei (z. B. `python-3.x.y-amd64.exe`) landet im Ordner **Downloads**.

---

### Schritt 3: Python installieren

1. Die heruntergeladene Datei doppelt anklicken. Fragt Windows
   „Möchten Sie zulassen …?“ → **Ja**.
2. **Ganz wichtig:** Unten den Haken bei **„Add python.exe to PATH“** setzen.
3. Erst dann auf **„Install Now“** klicken.

![Python-Installer: Haken bei Add python.exe to PATH](bilder/03_python_installer.svg)

4. Warten, bis „Setup was successful“ erscheint, dann **Close**.

> Haken vergessen? Den Installer noch einmal starten, **„Modify“** bzw.
> **„Repair“** wählen und den Haken setzen – oder Python über
> „Einstellungen → Apps“ deinstallieren und Schritt 3 wiederholen.
>
> Startet statt des Fensters oben ein schwarzes Fenster „Python install
> manager“, alle Fragen mit `y` und **Enter** beantworten.

---

### Schritt 4: Eingabeaufforderung öffnen und Python prüfen

Die **Eingabeaufforderung** (auch „CMD“) ist ein schwarzes Fenster, in das
man Befehle tippt. Sie wird in dieser Anleitung oft gebraucht.

1. **Windows-Taste** auf der Tastatur drücken (oder unten auf das
   Start-Symbol klicken).
2. `cmd` eintippen.
3. Auf **„Eingabeaufforderung“** klicken.

![Eingabeaufforderung über das Startmenü öffnen](bilder/01_cmd_oeffnen.svg)

Jetzt diese zwei Befehle eintippen, nach jedem **Enter** drücken:

```bat
python --version
python -m pip --version
```

![Python in der Eingabeaufforderung prüfen](bilder/04_python_pruefen.svg)

**Geklappt**, wenn bei beiden eine Versionsnummer erscheint.

> Kommt „Python wurde nicht gefunden“ oder öffnet sich der Microsoft Store:
> Das Fenster schließen und **ein neues** öffnen (ein altes Fenster kennt
> das frisch installierte Python noch nicht). Hilft das nicht, fehlt der
> PATH-Haken → Schritt 3.

Die Eingabeaufforderung kannst du jetzt mit dem **✕** schließen.

---

### Schritt 5: Projekt herunterladen

1. Im Browser öffnen:
   **https://github.com/k30091355-sudo/Full-Reax.-Test-Bibliothek-ESP32**
2. Auf den grünen Knopf **„<> Code“** klicken.
3. **„Download ZIP“** anklicken.

![Projekt auf GitHub als ZIP herunterladen](bilder/05_github_zip.svg)

Die Datei `Full-Reax.-Test-Bibliothek-ESP32-main.zip` landet im Ordner
**Downloads**.

---

### Schritt 6: ZIP-Datei entpacken

Windows kann mit Dateien in einer ZIP-Datei nicht richtig arbeiten – sie
müssen erst ausgepackt werden.

1. Den **Explorer** öffnen (gelbes Ordner-Symbol unten in der Taskleiste
   oder **Windows-Taste + E**) und links auf **Downloads** klicken.
2. Die ZIP-Datei mit der **rechten** Maustaste anklicken.
3. **„Alle extrahieren…“** wählen.

![ZIP-Datei mit Alle extrahieren entpacken](bilder/06_zip_entpacken.svg)

4. Im nächsten Fenster nichts ändern, nur **„Extrahieren“** klicken.

![Dialog ZIP-komprimierte Ordner extrahieren](bilder/07_extrahieren.svg)

Es öffnet sich ein Ordner `Full-Reax.-Test-Bibliothek-ESP32-main`. Liegt
darin **noch einmal** ein Ordner mit demselben Namen, diesen doppelt
anklicken. Du bist im richtigen Ordner, wenn du `docs`, `examples`,
`lcdlib`, `pc`, `tools` siehst. Das ist ab jetzt der **Projektordner**.

---

### Schritt 7: Eingabeaufforderung im Projektordner öffnen

Diesen Schritt brauchst du **jedes Mal**, wenn du später etwas mit dem ESP32
machst. Ein Trick erspart das mühsame Eintippen von Ordnerpfaden:

1. Im Explorer im Projektordner **oben in die Adresszeile** klicken (dort,
   wo der Pfad steht). Der Pfad wird blau markiert.
2. `cmd` eintippen – das ersetzt den Pfad.
3. **Enter** drücken.

![Eingabeaufforderung direkt im Projektordner öffnen](bilder/08_cmd_im_ordner.svg)

Das schwarze Fenster öffnet sich **direkt im Projektordner**. Zur Kontrolle
`dir` eintippen und **Enter** drücken:

![Eingabeaufforderung im Projektordner](bilder/09_cmd_ergebnis.svg)

**Geklappt**, wenn `lcdlib`, `examples` und `pc` in der Liste stehen.

> Tipp: Den Projektordner kannst du an einen einfacheren Ort verschieben,
> z. B. nach `Dokumente`. Danach einfach dort Schritt 7 machen.

---

### Schritt 8: Werkzeuge installieren

In der Eingabeaufforderung aus Schritt 7 eintippen:

```bat
python -m pip install esptool mpremote
```

![Werkzeuge esptool und mpremote installieren](bilder/10_pip.svg)

**Geklappt**, wenn am Ende `Successfully installed …` steht.

| Werkzeug | Wofür |
|---|---|
| `esptool` | MicroPython auf den ESP32 schreiben (nur einmal nötig, Schritt 12) |
| `mpremote` | Dateien auf den ESP32 kopieren und Programme starten |

**Teil A ist fertig.** Er muss auf diesem PC nie wiederholt werden.

---

## Teil B – ESP32 vorbereiten

### Schritt 9: Verkabeln

LCD und Taster nach **[HARDWARE.md](HARDWARE.md)** anschließen. Kurzfassung
für die Standard-Pins:

| LCD-Adapter | ESP32 | | Taster | ESP32 |
|---|---|---|---|---|
| GND | GND | | ↑ | GPIO 32 |
| VCC | 5V (VIN) | | ↓ | GPIO 33 |
| SDA | GPIO 21 | | ← | GPIO 25 |
| SCL | GPIO 22 | | → | GPIO 26 |
| | | | OK | GPIO 27 |

Jeder Taster kommt mit dem anderen Bein an **GND**.

---

### Schritt 10: ESP32 anschließen und COM-Port finden

Der PC spricht mit dem ESP32 über einen **COM-Port** (z. B. `COM3`). Diese
Nummer brauchst du gleich.

1. ESP32 mit dem USB-Kabel an den PC stecken.
2. Mit der **rechten** Maustaste auf das **Start-Symbol** klicken.
3. **„Geräte-Manager“** wählen.
4. Auf **„Anschlüsse (COM & LPT)“** klicken, damit es aufklappt.

![COM-Port im Geräte-Manager finden](bilder/11_geraete_manager.svg)

Der Eintrag heißt z. B. **„Silicon Labs CP210x USB to UART Bridge (COM3)“**
oder **„USB-SERIAL CH340 (COM5)“**. Die Zahl hinter `COM` aufschreiben.

**Kein solcher Eintrag?**
- Ein anderes USB-Kabel probieren (das ist der häufigste Grund).
- Treiber installieren – auf dem Chip neben dem USB-Anschluss steht, welcher:
  `CP2102` → im Browser nach „CP210x VCP Driver Silicon Labs“ suchen;
  `CH340` → nach „CH340 Driver WCH“ suchen. Installieren, ESP32 aus- und
  wieder einstecken.

Es geht auch ohne Geräte-Manager, in der Eingabeaufforderung:
```bat
python -m mpremote connect list
```

> In allen Befehlen dieser Anleitung steht `COM3`. **Ersetze das immer durch
> deine Nummer.**

---

### Schritt 11: MicroPython herunterladen

MicroPython ist das „Betriebssystem“ für den ESP32, damit er Python-Programme
versteht.

1. Im Browser öffnen: **https://micropython.org/download/ESP32_GENERIC/**
2. Unter „Firmware → Releases“ in der **obersten** Zeile (mit „latest“)
   auf **`.bin`** klicken.

![MicroPython-Firmware für ESP32 herunterladen](bilder/12_micropython_download.svg)

3. Die Datei (z. B. `ESP32_GENERIC-20xxxxxx-v1.xx.x.bin`) aus **Downloads**
   mit der Maus in den **Projektordner** ziehen.

> Hast du einen **ESP32-S3** oder **ESP32-C3** (steht auf dem Chip)? Dann
> stattdessen `ESP32_GENERIC_S3` bzw. `ESP32_GENERIC_C3` herunterladen und in
> Schritt 12 `--chip esp32s3` bzw. `esp32c3` sowie `0x0` statt `0x1000`
> verwenden.

---

### Schritt 12: MicroPython auf den ESP32 schreiben (flashen)

Eingabeaufforderung im Projektordner öffnen (Schritt 7). Dann zwei Befehle,
`COM3` durch deine Nummer ersetzen:

**1. Speicher löschen:**
```bat
python -m esptool --chip esp32 --port COM3 erase_flash
```

**2. MicroPython schreiben** (alles in **eine** Zeile):
```bat
python -m esptool --chip esp32 --port COM3 --baud 460800 write_flash -z 0x1000 ESP32_GENERIC-20xxxxxx-v1.xx.x.bin
```

> **Tipp gegen Tippfehler beim Dateinamen:** Nur `ESP32` tippen und die
> **Tab-Taste** (↹) drücken – Windows ergänzt den Namen selbst.

![MicroPython mit esptool auf den ESP32 schreiben](bilder/14_flashen.svg)

**Geklappt**, wenn `Hash of data verified.` erscheint.

**Bleibt es bei `Connecting.....` stehen?** Befehl noch einmal starten und
die **BOOT-Taste** auf dem ESP32 gedrückt halten, bis Prozentzahlen
erscheinen:

![ESP32-Board mit BOOT-Taste](bilder/13_esp32_boot.svg)

> Neuere esptool-Versionen schreiben `erase-flash` und `write-flash` mit
> Bindestrich. Beide Schreibweisen funktionieren.

---

### Schritt 13: Testen, ob MicroPython läuft

```bat
python -m mpremote connect COM3 repl
```

Es erscheint `>>>`. Das ist die MicroPython-Konsole **auf dem ESP32**.
Eintippen:

```python
print("Hallo")
```

Der ESP32 antwortet `Hallo`. Beenden mit **Strg + ]** (bei manchen
Tastaturen **Strg + X**).

**Teil B ist fertig.** Für diesen ESP32 nie wieder nötig.

---

## Teil C – Bibliothek und erste Programme

### Schritt 14: lcdlib auf den ESP32 kopieren

**Am einfachsten – per Doppelklick:**

1. Im Explorer im Projektordner den Ordner **`tools`** öffnen.
2. **`install_windows.bat`** doppelt anklicken.

![lcdlib mit Doppelklick auf install_windows.bat installieren](bilder/15_install_bat.svg)

**Geklappt**, wenn `lcdlib 1.0.0 installiert` und `Fertig!` erscheint.
Fenster mit einer beliebigen Taste schließen.

> Fragt Windows „Der Computer wurde durch Windows geschützt“: auf
> **„Weitere Informationen“** und dann **„Trotzdem ausführen“** klicken.
> Die Datei ist ein einfaches Skript, das man mit dem Editor ansehen kann
> (Rechtsklick → „Bearbeiten“ bzw. „In Editor öffnen“).

**Oder als Befehl** in der Eingabeaufforderung im Projektordner:
```bat
python -m mpremote connect COM3 cp -r lcdlib :
```

**Kompilierte Version** (braucht weniger Speicher auf dem ESP32 –
empfohlen für große Programme):
```bat
python -m pip install mpy-cross
tools\install_windows.bat COM3 mpy
```

---

### Schritt 15: LCD-Adresse finden

Jedes LCD hat eine Adresse, meistens `0x27` oder `0x3F`.

```bat
python -m mpremote connect COM3 run examples\00_i2c_scanner.py
```

Ausgabe z. B.:
```
I2C-Geräte gefunden:
0x27   PCF8574 (LCD-Adapter, Standard)
```

Steht dort eine andere Adresse als `0x27`, musst du sie in den Beispielen
ändern (`address=0x3F`). Wie man eine Datei ändert, steht in Schritt 18.

---

### Schritt 16: Hallo Welt

```bat
python -m mpremote connect COM3 run examples\01_hallo_welt.py
```

![LCD zeigt LCD FUNKTIONIERT](bilder/16_lcd_hallo.svg)

**Leuchtet das LCD, zeigt aber nichts?** Mit einem kleinen Schraubendreher
am blauen Drehregler (Poti) hinten auf dem LCD-Adapter drehen – das ist der
Kontrast.

---

### Schritt 17: Menü mit Tasten

```bat
python -m mpremote connect COM3 run examples\04_menue.py
```

Mit ↑ ↓ wählen, mit OK öffnen. Beenden: in der Eingabeaufforderung
**Strg + C** drücken.

`mpremote run` startet ein Programm **vom PC aus**, ohne es auf den ESP32 zu
kopieren – ideal zum Ausprobieren. Die anderen Beispiele im Ordner
`examples` startest du genauso, nur mit anderem Dateinamen. Was jedes
Beispiel auf dem LCD zeigt, steht mit Bildern in **[SKIZZEN.md](SKIZZEN.md)**.

---

### Schritt 18: Eigenes Programm, das beim Einschalten startet

Der ESP32 startet nach dem Einschalten automatisch die Datei **`main.py`**.

**1. Beispiel als `main.py` kopieren und im Editor öffnen:**
```bat
copy examples\04_menue.py main.py
notepad main.py
```

![main.py im Windows-Editor bearbeiten](bilder/17_editor.svg)

**2.** Oben Pins und Adresse an deine Verkabelung anpassen und mit
**Strg + S** speichern. Ein ganz kleines eigenes Programm sieht so aus:

```python
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("HALLO", lambda: lcdlib.message("HALLO!"))
menu.add("NAME", lambda: lcdlib.message(lcdlib.input_text("NAME") or "-"))
menu.run()
```

**3.** Auf den ESP32 kopieren und neu starten:
```bat
python -m mpremote connect COM3 cp main.py :main.py
python -m mpremote connect COM3 reset
```

Jetzt startet das Menü bei jedem Einschalten von selbst – auch ohne PC, z. B.
an einem USB-Netzteil.

Autostart wieder entfernen:
```bat
python -m mpremote connect COM3 rm :main.py
```

> Warum `notepad` und nicht Rechtsklick → Neu → Textdokument? Weil Windows
> sonst heimlich `main.py.txt` daraus macht und der ESP32 die Datei nicht
> findet.

---

## Teil D – Extras

### Messwerte per WLAN an den PC senden (Excel)

**1. Empfänger am PC starten** (Eingabeaufforderung im Projektordner):
```bat
cd pc
python receiver.py
```

![WLAN-Empfänger am PC starten](bilder/18_empfaenger.svg)

**2. Firewall:** Beim ersten Start fragt Windows nach. Haken bei
**„Private Netzwerke“** lassen und **„Zugriff zulassen“** klicken.

![Windows-Firewall: Zugriff zulassen](bilder/19_firewall.svg)

> Ist das WLAN zu Hause in Windows als „Öffentliches Netzwerk“ eingestellt,
> kommen keine Daten an. Umstellen: **Einstellungen → Netzwerk und
> Internet → WLAN → (dein WLAN) → Netzwerkprofiltyp: Privat**.

**3. ESP32-Programm anpassen:** `examples\11_wlan_transfer.py` im Editor
öffnen (`notepad examples\11_wlan_transfer.py`), WLAN-Name, Passwort und die
IP aus dem Empfänger-Fenster eintragen:
```python
transfer.configure(ip="192.168.178.50", port=5000)
```

**4. Ein zweites Eingabeaufforderungs-Fenster** im Projektordner öffnen
(Schritt 7 – das erste läuft weiter!) und starten:
```bat
python -m mpremote connect COM3 run examples\11_wlan_transfer.py
```

**5.** Im Ordner `pc` die Datei **`messdaten.csv`** doppelt anklicken – Excel
öffnet sie mit richtigen Spalten:

![messdaten.csv in Excel](bilder/20_excel.svg)

> Excel-Datei nicht offen lassen, während der Empfänger läuft – Excel sperrt
> die Datei. Zum Anschauen den Empfänger mit **Strg + C** beenden oder die
> Datei vorher kopieren.

Empfänger ohne ESP32 testen (zweites Fenster, im Ordner `pc`):
```bat
python send_test.py --count 5
```

Weitere Optionen des Empfängers:
```bat
python receiver.py --port 5001 --file versuch1.csv
python receiver.py --columns "Datum,Uhrzeit,Temperatur,Luftfeuchtigkeit"
python receiver.py --config receiver_config.json
python receiver.py --add-new-columns
```

---

### Ohne ESP32 ausprobieren (Simulator)

Der Simulator zeigt das LCD im schwarzen Fenster. Tasten: Pfeiltasten (oder
w/a/s/d) und Enter, beenden mit `q`.

```bat
python tools\simulator.py examples\04_menue.py
python tools\simulator.py examples\05_tastatur.py --size 16x2
python tools\simulator.py main.py
```

Für Entwickler – automatische Tests (225 Stück, mit LCD-Emulator):
```bat
python -m pip install pytest
python -m pytest tests
```

---

# Weg 2 – Nur mit Thonny

**Thonny** ist ein kostenloses Programm, in dem man Python-Programme
schreibt und mit einem Klick auf dem ESP32 startet. Dafür brauchst du weder
die Eingabeaufforderung noch Befehle. Thonny bringt sein eigenes Python mit,
**Teil A Schritt 2–4 und 8 entfallen** also.

| Schritt | Was | Wie oft? |
|---|---|---|
| T1–T4 | Thonny installieren, Projekt herunterladen | einmal |
| T5–T8 | ESP32 verbinden, MicroPython installieren | einmal pro ESP32 |
| T9 | Bibliothek auf den ESP32 | einmal (und nach Updates) |
| T10–T13 | Programme starten, Autostart, WLAN → Excel | immer wieder |

---

### Schritt T1: Thonny herunterladen

1. Im Browser öffnen: **https://thonny.org**
2. Oben rechts mit der Maus auf **„Windows“** zeigen.
3. Den **Installer** anklicken (Datei `thonny-4.x.x.exe`).

![Thonny auf thonny.org herunterladen](bilder/30_thonny_download.svg)

---

### Schritt T2: Thonny installieren

1. Die Datei aus **Downloads** doppelt anklicken.
2. Bei der Frage nach dem Installationsmodus **„Install for me only
   (recommended)“** wählen.
3. Immer **„Next“** klicken, dann **„Install“**, am Ende **„Finish“**.

> Meldet Windows „Der Computer wurde durch Windows geschützt“: **„Weitere
> Informationen“** → **„Trotzdem ausführen“**.

---

### Schritt T3: Projekt herunterladen und entpacken

Genau wie in Weg 1: **[Schritt 5](#schritt-5-projekt-herunterladen)**
(ZIP von GitHub laden) und **[Schritt 6](#schritt-6-zip-datei-entpacken)**
(„Alle extrahieren…“). Merke dir, wo der Projektordner liegt (der Ordner, in
dem `lcdlib`, `examples` und `pc` liegen).

---

### Schritt T4: Thonny zum ersten Mal starten

1. **Windows-Taste**, `thonny` tippen, **Enter**.
2. Beim ersten Start fragt Thonny nach der Sprache: **„Deutsch“** wählen.
3. **„Let's go!“** klicken.

![Thonny beim ersten Start: Sprache wählen](bilder/31_thonny_erststart.svg)

---

### Schritt T5: ESP32 anschließen

ESP32 mit dem USB-Kabel (Datenkabel!) an den PC stecken. Wird er nicht
erkannt, fehlt meistens ein Treiber → **[Schritt 10](#schritt-10-esp32-anschließen-und-com-port-finden)**,
Abschnitt „Kein solcher Eintrag?“.

---

### Schritt T6: Thonny auf den ESP32 umstellen

Thonny startet Programme zuerst am PC. So stellst du es auf den ESP32 um:

1. Oben im Menü auf **„Werkzeuge“** klicken.
2. **„Optionen...“** wählen.

![Thonny: Werkzeuge, Optionen öffnen](bilder/32_thonny_menue.svg)

> Schneller geht es mit einem Klick **unten rechts** auf den
> Interpreter-Namen. Dort lässt sich ebenfalls „MicroPython (ESP32)“ wählen.

Im Fenster **„Thonny Extras“** auf den Reiter **„Interpreter“**:

1. Oben **„MicroPython (ESP32)“** wählen.
2. Bei „Port oder WebREPL“ deinen ESP32 wählen (z. B. „Silicon Labs CP210x …
   (COM3)“ oder „USB-SERIAL CH340 …“). Steht dort nur „Versuche den Port
   automatisch zu erkennen“, geht das meistens auch.
3. **Noch nicht OK klicken**, falls auf dem ESP32 noch kein MicroPython ist –
   dann zuerst Schritt T7.

![Thonny: Interpreter MicroPython ESP32 wählen](bilder/21_thonny.svg)

---

### Schritt T7: MicroPython auf den ESP32 installieren (nur einmal)

Im selben Fenster auf den blauen Link **„MicroPython installieren oder
aktualisieren (esptool)“** klicken. Es öffnet sich ein Fenster (auf
Englisch):

1. **Target port:** deinen ESP32 wählen
2. **MicroPython family:** `ESP32` (für ESP32-S3/C3 entsprechend
   `ESP32-S3`/`ESP32-C3`)
3. **variant:** `Espressif • ESP32 / WROOM`
4. **version:** die vorgeschlagene (neueste) lassen
5. **„Install“** klicken

![Thonny: MicroPython auf den ESP32 installieren](bilder/33_thonny_esptool.svg)

Warten, bis **„Done!“** erscheint (etwa 1 Minute), dann **„Close“** und
im Optionen-Fenster **„OK“**.

> Bleibt es hängen oder kommt ein Verbindungsfehler: Noch einmal „Install“
> klicken und dabei die **BOOT-Taste** am ESP32 gedrückt halten
> (Bild in [Schritt 12](#schritt-12-micropython-auf-den-esp32-schreiben-flashen)).

---

### Schritt T8: Prüfen, ob Thonny mit dem ESP32 verbunden ist

Unten im Bereich **„Kommandozeile“** steht jetzt `MicroPython v1.…` und
`>>>`. Dort `print("Hallo")` eintippen und **Enter** drücken – der ESP32
antwortet `Hallo`.

![Thonny ist mit dem ESP32 verbunden](bilder/34_thonny_verbunden.svg)

**Keine Verbindung?** Den roten **STOP**-Knopf in der Werkzeugleiste
drücken – Thonny verbindet sich dann neu. Hilft das nicht: USB-Stecker
kurz ziehen und wieder einstecken, dann wieder STOP.

---

### Schritt T9: lcdlib auf den ESP32 hochladen

1. Im Menü **„Ansicht“** → **„Dateien“** anklicken. Links erscheinen zwei
   Bereiche: oben **„Dieser Computer“**, unten **„MicroPython device“**
   (= der ESP32).
2. Oben zum **Projektordner** gehen: Ordner doppelt anklicken, bis du
   `lcdlib`, `examples` und `pc` siehst.
3. **`lcdlib`** mit der **rechten** Maustaste anklicken → **„Upload nach /“**.

![Thonny: Ordner lcdlib auf den ESP32 hochladen](bilder/35_thonny_upload.svg)

Das Hochladen dauert etwa eine Minute. **Geklappt**, wenn unten bei
„MicroPython device“ der Ordner `lcdlib` steht:

![Thonny: lcdlib liegt auf dem ESP32](bilder/36_thonny_upload_fertig.svg)

> Fragt Thonny, ob vorhandene Dateien überschrieben werden sollen (z. B.
> bei einem Update der Bibliothek): mit **„Ja“** bzw. **„OK“** bestätigen.

---

### Schritt T10: LCD-Adresse finden

1. Oben bei „Dieser Computer“ den Ordner **`examples`** doppelt anklicken.
2. **`00_i2c_scanner.py`** doppelt anklicken – die Datei öffnet sich im
   Editor.
3. Auf den grünen **▶**-Knopf klicken (oder **F5**).

Unten in der Kommandozeile steht die Adresse:

![Thonny: Ausgabe des I2C-Scanners und Fehlermeldung](bilder/38_thonny_meldungen.svg)

Steht dort nicht `0x27`, in den Beispielen `address=0x27` durch deine
Adresse ersetzen. Fehlermeldungen der Bibliothek erscheinen ebenfalls in
der Kommandozeile und beginnen mit `LCD ERROR:` – sie sagen, was zu tun ist.

---

### Schritt T11: Beispiele starten und stoppen

1. Ein Beispiel aus `examples` doppelt anklicken, z. B.
   **`01_hallo_welt.py`** oder **`04_menue.py`**.
2. **▶** (oder **F5**) startet es **auf dem ESP32**.
3. Der rote **STOP**-Knopf beendet es – auch ein laufendes Menü.

![Thonny: Beispiel öffnen und starten](bilder/37_thonny_starten.svg)

Du kannst den Code im Editor direkt ändern (z. B. Pins oder Texte) und mit
▶ sofort ausprobieren. Was jedes Beispiel auf dem LCD zeigt, steht mit
Bildern in **[SKIZZEN.md](SKIZZEN.md)**.

> **Eigenes Programm schreiben:** Menü **„Datei“ → „Neu“**, Code eintippen,
> ▶ drücken. Thonny fragt beim ersten ▶, wo gespeichert werden soll:
> **„Dieser Computer“** wählen und einen Namen wie `mein_menue.py` eingeben.

---

### Schritt T12: Programm beim Einschalten automatisch starten

Der ESP32 startet nach dem Einschalten automatisch die Datei **`main.py`**.

1. Dein Programm (oder z. B. `04_menue.py`) im Editor öffnen.
2. Menü **„Datei“ → „Speichern unter ...“**.
3. **„MicroPython device“** wählen.
4. Als Dateiname **`main.py`** eingeben → **OK**.

![Thonny: Programm als main.py auf dem ESP32 speichern](bilder/39_thonny_main.svg)

Zum Testen den ESP32 vom USB trennen und an ein USB-Netzteil stecken –
oder die **EN**-Taste drücken. Das Programm startet von selbst.

- **Später ändern:** unten bei „MicroPython device“ `main.py` doppelt
  anklicken, ändern, **Strg + S** – gespeichert wird direkt auf dem ESP32.
- **Autostart entfernen:** `main.py` bei „MicroPython device“ mit der
  rechten Maustaste anklicken → **„Löschen“**.
- Solange Thonny verbunden ist, hält es ein laufendes `main.py` an, damit
  du arbeiten kannst. Das ist normal.

---

### Schritt T13: Messwerte per WLAN an den PC senden (Excel)

Der Empfänger `pc\receiver.py` läuft **auf dem PC**, das Sendeprogramm
**auf dem ESP32**. Thonny kann immer nur eins von beiden – deshalb wird
umgeschaltet. Der Interpreter-Name **unten rechts** in Thonny ist der
Schalter: ein Klick darauf, dann **„Lokales Python 3“** (= PC) oder
**„MicroPython (ESP32)“** wählen.

**1. IP-Adresse des PCs herausfinden**
- Unten rechts **„Lokales Python 3“** wählen.
- Bei „Dieser Computer“ den Ordner `pc` öffnen, **`receiver.py`** doppelt
  anklicken, **▶**.
- In der Kommandozeile steht z. B. `ip="192.168.178.50", port=5000`.
  Diese Zeile notieren.
- Fragt die **Windows-Firewall** nach: Haken bei „Private Netzwerke“ →
  **„Zugriff zulassen“** (Bild in [Teil D](#messwerte-per-wlan-an-den-pc-senden-excel)).
- **STOP** drücken.

**2. Sendeprogramm auf den ESP32**
- Unten rechts **„MicroPython (ESP32)“** wählen.
- `examples\11_wlan_transfer.py` öffnen. WLAN-Name, Passwort und die IP
  aus Teil 1 eintragen:
  ```python
  transfer.connect("MeinWLAN", "MeinPasswort")
  transfer.configure(ip="192.168.178.50", port=5000)
  ```
- Wie in Schritt T12 als **`main.py`** auf dem ESP32 speichern.

**3. Empfänger starten und messen**
- Unten rechts wieder **„Lokales Python 3“** wählen, `receiver.py`
  öffnen, **▶**.
- Am ESP32 die **EN**-Taste drücken. Das Programm startet, verbindet sich
  mit dem WLAN und sendet. Die Messwerte erscheinen in Thonnys
  Kommandozeile.
- Zum Schluss **STOP** drücken und `pc\messdaten.csv` doppelt anklicken –
  Excel öffnet die Tabelle (Bild in [Teil D](#messwerte-per-wlan-an-den-pc-senden-excel)).

> **Noch einfacher**, falls Python wie in Weg 1 (Schritt 2–3) installiert
> ist: `receiver.py` im Explorer **doppelt anklicken**. Dann läuft der
> Empfänger in einem eigenen Fenster, und Thonny bleibt die ganze Zeit mit
> dem ESP32 verbunden – kein Umschalten nötig.
>
> ![WLAN-Empfänger mit Doppelklick starten](bilder/40_receiver_doppelklick.svg)

---

### Was in Thonny nicht geht

| Was | Stattdessen |
|---|---|
| Simulator `tools\simulator.py` (LCD ohne ESP32) | braucht ein schwarzes Fenster → [Weg 1, Teil D](#ohne-esp32-ausprobieren-simulator) |
| kompilierte Version (`.mpy`, weniger Speicher) | [Weg 1, Schritt 14](#schritt-14-lcdlib-auf-den-esp32-kopieren) – nur nötig bei `MemoryError` |
| automatische Tests (`pytest`) | nur für Entwickler, [Weg 1, Teil D](#ohne-esp32-ausprobieren-simulator) |

### Fehlersuche in Thonny

Thonnys eigene Meldungen sind teilweise auf Englisch.

| Meldung / Problem | Lösung |
|---|---|
| `Could not connect` / `Device is busy or does not respond` | roten **STOP**-Knopf drücken; USB kurz ziehen; anderes Programm mit dem ESP32 (z. B. Eingabeaufforderung mit `repl`) schließen |
| `Couldn't find the device automatically` | in Schritt T6 den Port von Hand wählen |
| Kein Port in der Liste | Datenkabel und Treiber → [Schritt 10](#schritt-10-esp32-anschließen-und-com-port-finden) |
| `ImportError: no module named 'lcdlib'` | Schritt T9: `lcdlib` muss unten bei „MicroPython device“ stehen |
| ▶ startet das Programm am PC statt auf dem ESP32 | unten rechts steht „Lokales Python 3“ → auf „MicroPython (ESP32)“ umstellen |
| `MemoryError` | kompilierte Version über [Weg 1, Schritt 14](#schritt-14-lcdlib-auf-den-esp32-kopieren) |
| Alles andere mit `LCD ERROR:` | siehe [Fehlersuche](#fehlersuche) unten |

---

# Auf einem anderen Computer weiterarbeiten

Dein fertiges Projekt steckt **im ESP32**, nicht im PC: MicroPython,
`lcdlib` und dein Programm `main.py` sind dort gespeichert. Der ESP32 läuft
deshalb überall, wo er Strom bekommt – am USB-Netzteil, an einer Powerbank
oder an jedem beliebigen Computer.

### Was am neuen Computer nötig ist

| Was willst du? | Was tun | Dauer |
|---|---|---|
| Programm **nur benutzen** | ESP32 einstecken – fertig | 0 Min. |
| Programm **ändern** mit Thonny | [T1–T2](#schritt-t1-thonny-herunterladen) Thonny installieren, [T4](#schritt-t4-thonny-zum-ersten-mal-starten) Sprache, [T6](#schritt-t6-thonny-auf-den-esp32-umstellen) „MicroPython (ESP32)“ wählen (**OK**, kein Install) – dann unten bei „MicroPython device“ `main.py` doppelt anklicken, ändern, **Strg + S** | ca. 10 Min. |
| Programm **ändern** mit der Eingabeaufforderung | [Schritt 2–4](#schritt-2-python-herunterladen) Python, dann `python -m pip install mpremote` | ca. 10–15 Min. |
| **WLAN → Excel** auf dem neuen PC | wie oben, dazu Projekt-ZIP ([Schritt 5–6](#schritt-5-projekt-herunterladen)) für den Ordner `pc`, Firewall erlauben und **neue IP eintragen** (siehe unten) | ca. 15–20 Min. |
| ESP32 wird nicht erkannt | USB-Treiber ([Schritt 10](#schritt-10-esp32-anschließen-und-com-port-finden)) | + ca. 10 Min. |

**Nicht noch einmal nötig:** MicroPython flashen, `lcdlib` kopieren,
verkabeln – das ist alles schon auf bzw. am ESP32.

### Achtung beim WLAN-Empfänger: neue IP-Adresse

Jeder Computer hat im WLAN eine **eigene IP-Adresse**. Der ESP32 sendet aber
weiter an die IP des alten Computers. Deshalb:

1. Am neuen PC `pc\receiver.py` starten und die angezeigte Zeile ablesen,
   z. B. `ip="192.168.178.61", port=5000`.
2. In `main.py` auf dem ESP32 die IP ändern:
   ```python
   transfer.configure(ip="192.168.178.61", port=5000)
   ```
   - **Thonny:** bei „MicroPython device“ `main.py` doppelt anklicken,
     ändern, **Strg + S**.
   - **Eingabeaufforderung:** `python -m mpremote connect COM3 cp :main.py .`
     holt die Datei, `notepad main.py` zum Ändern, dann
     `python -m mpremote connect COM3 cp main.py :main.py` zurück.
3. ESP32 neu starten (**EN**-Taste).

Auch ein **anderes WLAN** (z. B. in der Schule statt zu Hause) muss in
`main.py` eingetragen werden: `transfer.connect("WLAN-Name", "Passwort")`.

### Tipp: Dein Programm sichern

Hebe eine Kopie von `main.py` **außerhalb** des ESP32 auf – auf einem
USB-Stick, in der Cloud oder auf GitHub. So holst du sie vom ESP32:

| Weg | So geht's |
|---|---|
| Thonny | bei „MicroPython device“ `main.py` mit der rechten Maustaste anklicken → **„Download nach …“** |
| Eingabeaufforderung | `python -m mpremote connect COM3 cp :main.py .` (die Datei landet im aktuellen Ordner) |

Hat dein Programm weitere eigene Dateien auf dem ESP32 (z. B.
`einstellungen.json` oder eigene `.py`-Dateien), diese genauso sichern.

### Ein neuer ESP32 mit deinem gesicherten Programm

Ist der ESP32 kaputt oder willst du einen zweiten bauen: mit der
gesicherten `main.py` ist er in **etwa 10 Minuten** fertig.

| Schritt | Thonny | Eingabeaufforderung |
|---|---|---|
| 1. MicroPython installieren | [T7](#schritt-t7-micropython-auf-den-esp32-installieren-nur-einmal) | [Schritt 11–12](#schritt-11-micropython-herunterladen) |
| 2. lcdlib auf den ESP32 | [T9](#schritt-t9-lcdlib-auf-den-esp32-hochladen) | [Schritt 14](#schritt-14-lcdlib-auf-den-esp32-kopieren) |
| 3. `main.py` als Autostart | gesicherte Datei öffnen → [T12](#schritt-t12-programm-beim-einschalten-automatisch-starten) | `python -m mpremote connect COM3 cp main.py :main.py` |

Danach den neuen ESP32 genauso verkabeln wie den alten – Pins und Adresse
stehen oben in deiner `main.py`.

---

# Nachschlagen

### Alle mpremote-Befehle

Immer in der Eingabeaufforderung im Projektordner; `COM3` durch deine Nummer
ersetzen.

| Befehl | Wirkung |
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
| `python -m mpremote connect COM3 rm -r :lcdlib` | Ordner löschen |
| `python -m mpremote connect COM3 mkdir :daten` | Ordner anlegen |
| `python -m mpremote connect COM3 df` | freier Speicher |
| `python -m mpremote connect COM3 reset` | ESP32 neu starten |
| `python -m mpremote connect COM3 exec "import lcdlib; print(lcdlib.__version__)"` | einen Befehl ausführen |
| `python -m mpremote connect COM3 mip install github:k30091355-sudo/Full-Reax.-Test-Bibliothek-ESP32` | Bibliothek direkt von GitHub installieren |

Ist nur **ein** ESP32 angeschlossen, kann `connect COM3` weggelassen werden.
Befehle lassen sich mit `+` verketten, z. B. kopieren und sofort starten:
```bat
python -m mpremote connect COM3 cp -r lcdlib : + run examples\04_menue.py
```

**Nützliche Tasten in der Eingabeaufforderung**

| Taste | Wirkung |
|---|---|
| ↑ | letzten Befehl wiederholen (nochmal ↑ = vorletzten …) |
| Tab ↹ | Datei- und Ordnernamen ergänzen |
| Strg + C | laufendes Programm abbrechen |
| `cls` + Enter | Fenster leeren |

### Alle Import-Befehle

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
sie das erste Mal benutzt – das spart Speicher.

Die vollständige Befehlsliste steht in **[BEFEHLE.md](BEFEHLE.md)**,
Code-Beispiele mit Bildschirm-Skizzen in **[SKIZZEN.md](SKIZZEN.md)**.

### Fehlersuche

| Problem | Lösung |
|---|---|
| „Python wurde nicht gefunden“ / Microsoft Store öffnet sich | neues CMD-Fenster öffnen; sonst PATH-Haken vergessen → Schritt 3 |
| „Der Befehl … ist falsch geschrieben oder konnte nicht gefunden werden“ | Tippfehler? Befehl lieber kopieren (Strg + C / Strg + V) |
| `can't open file` / `No such file` | Eingabeaufforderung ist nicht im Projektordner → Schritt 7, mit `dir` prüfen |
| `could not open port 'COM3'` / „Zugriff verweigert“ | Port belegt: Thonny, Arduino-IDE oder zweites Fenster mit `repl` schließen |
| `no device found` / kein COM-Port | anderes USB-Kabel (Datenkabel!), Treiber → Schritt 10 |
| esptool hängt bei `Connecting.....` | BOOT-Taste gedrückt halten → Schritt 12 |
| `ImportError: no module named 'lcdlib'` | Bibliothek nicht kopiert → Schritt 14; prüfen mit `python -m mpremote connect COM3 ls` |
| `LCD ERROR: ... Keine I2C-Geräte am Bus` | SDA/SCL vertauscht? GND verbunden? Pins in `init()` richtig? |
| `LCD ERROR: Adresse 0x27 nicht gefunden. Gefunden: 0x3F` | Adresse aus Schritt 15 übernehmen: `init(address=0x3F)` |
| LCD leuchtet, zeigt aber nichts | Kontrast-Poti am Adapter drehen; LCD mit 5 V versorgen |
| Nur schwarze Kästchen in Zeile 1 | LCD wird nicht angesprochen → Verkabelung/Adresse prüfen |
| Wirre Zeichen / Beleuchtung falsch | Adapter anders verdrahtet → `init(pin_map="ALT")` oder `backlight_active_low=True` |
| Ä/Ö/Ü falsch, ä/ö/ü richtig | normal, wenn schon 8 eigene Zeichen belegt sind; ROM prüfen: `init(rom="A02")` |
| Tasten reagieren nicht | `lcdlib.buttons(...)` aufgerufen? Taster gegen GND? In eigenen Schleifen `lcdlib.update()` aufrufen |
| Taste löst doppelt aus | `lcdlib.set_debounce(50)` erhöhen |
| `MemoryError` | kompilierte Version verwenden → Schritt 14 |
| `LCD ERROR: Keine Antwort vom LCD` mitten im Betrieb | Wackelkontakt/zu lange Kabel; `init(i2c_freq=100000)` |
| Empfänger bekommt nichts | gleiches WLAN? IP richtig? Firewall „Zugriff zulassen“? Netzwerk auf „Privat“? Mit `python send_test.py` testen |
| `Port 5000 schon belegt?` | Empfänger läuft schon in einem anderen Fenster, oder `--port 5001` verwenden |
| `Keine SD-Karte gefunden` | Pins prüfen, Karte FAT32, Modul mit 5 V wenn es einen Regler hat |
| `SD-Karte ist voll` / `Datei ... nicht gefunden` | lcdlib übersetzt die rohen `OSError`-Nummern in verständliche Sätze |
| `FALSCHES PASSWORT` / `WLAN NICHT GEFUNDEN` | erscheint sofort: Name/Passwort prüfen; der ESP32 kann nur **2,4-GHz**-WLAN |
| `Tastatur-Layout ist breiter als das LCD` | eigenes Layout kürzer machen; auf 8×2 nutzt lcdlib automatisch ein 8-Spalten-Layout |

Fehlermeldungen von lcdlib beginnen immer mit `LCD ERROR:` und sagen, was
zu tun ist. Wer lieber eine Ausnahme statt einer Bildschirmmeldung möchte:
`lcdlib.init(..., errors="raise")`.

Die Bilder dieser Anleitung erzeugt `python tools\anleitung_bilder.py`.
