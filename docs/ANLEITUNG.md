# Anleitung für Windows – Schritt für Schritt mit Thonny

Diese Anleitung ist für **Windows 10 und Windows 11**. Sie beginnt bei einem
PC, auf dem noch nichts installiert ist, und endet mit einem LCD-Menü, das du
mit Tasten bedienst.

Du brauchst dafür nur **ein einziges Programm: Thonny**. Damit schreibst du
Programme und startest sie mit einem Klick auf dem ESP32. Alles geht mit der
Maus, Befehle musst du nicht tippen.

**So liest du die Bilder**

| Zeichen | Bedeutung |
|---|---|
| ![Nummer](bilder/legende_nummer.svg) rote Nummer | Reihenfolge: zuerst 1, dann 2, dann 3 |
| Mauszeiger mit rotem Kreis | **hier klicken** |
| roter Rahmen | darauf kommt es an |
| grüner Rahmen / grüne Schrift | so soll das Ergebnis aussehen |

Die Bilder sind vereinfachte Zeichnungen, keine Bildschirmfotos. Dein Fenster
kann etwas anders aussehen – die Beschriftungen sind dieselben. Wo in den
Bildern `Name` steht, steht bei dir dein Windows-Benutzername.

---

## Überblick

| Teil | Schritte | Wie oft? | Dauer |
|---|---|---|---|
| [A – PC vorbereiten](#teil-a--pc-vorbereiten) | 1–6 | einmal pro PC | ca. 10 Minuten |
| [B – ESP32 vorbereiten](#teil-b--esp32-vorbereiten) | 7–11 | einmal pro ESP32 | ca. 10 Minuten + Verkabeln |
| [C – Bibliothek und Programme](#teil-c--bibliothek-und-programme) | 12–17 | immer wieder | wenige Minuten |
| [D – Messwerte an Excel senden](#teil-d--messwerte-per-wlan-an-excel-senden) | 18 | nach Bedarf | ca. 10 Minuten |
| [E – Ton mit Lautsprecher](#teil-e--ton-mit-lautsprecher-optional) | 19 | nach Bedarf | ca. 10 Minuten + Verkabeln |
| [F – Uhrzeitmodul](#teil-f--uhrzeitmodul-optional) | 20 | nach Bedarf | ca. 10 Minuten + Verkabeln |
| [Auf einem anderen Computer weiterarbeiten](#auf-einem-anderen-computer-weiterarbeiten) | | später | |
| [Nachschlagen](#nachschlagen) | Knöpfe, Imports, Fehlersuche | | |

**Tipp für den ersten Durchgang:** Erst nur das LCD anschließen (4 Kabel) und
„Hallo Welt“ starten. Klappt das, die Taster anschließen.

---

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

Für Teil A brauchst du den ESP32 noch nicht.

---

### Schritt 2: Thonny herunterladen

1. Im Browser öffnen: **https://thonny.org**
2. Oben rechts mit der Maus auf **„Windows“** zeigen.
3. Den **Installer** anklicken (Datei `thonny-4.x.x.exe`).

![Thonny auf thonny.org herunterladen](bilder/30_thonny_download.svg)

Die Datei landet im Ordner **Downloads**.

---

### Schritt 3: Thonny installieren

1. Die heruntergeladene Datei doppelt anklicken.
2. Bei der Frage nach dem Installationsmodus **„Install for me only
   (recommended)“** wählen.
3. Immer **„Next“** klicken, dann **„Install“**, am Ende **„Finish“**.

> Meldet Windows „Der Computer wurde durch Windows geschützt“: auf
> **„Weitere Informationen“** und dann **„Trotzdem ausführen“** klicken.

Python musst du **nicht** extra installieren – Thonny bringt es mit.

---

### Schritt 4: Projekt herunterladen

1. Im Browser öffnen:
   **https://github.com/k30091355-sudo/Full-Reax.-Test-Bibliothek-ESP32**
2. Rechts über der Dateiliste auf den grünen Knopf **„<> Code“** klicken
   (neben „Go to file“ und „Add file“). Ein Menü klappt auf.
3. Ganz **unten** im Menü **„Download ZIP“** anklicken.
   Alles darüber („Clone“, HTTPS/SSH/GitHub CLI, „Open in GitHub Copilot
   app“, „Open with GitHub Desktop“) brauchst du nicht.

![Projekt auf GitHub als ZIP herunterladen](bilder/05_github_zip.svg)

Die Datei `Full-Reax.-Test-Bibliothek-ESP32-main.zip` landet im Ordner
**Downloads**.

---

### Schritt 5: ZIP-Datei entpacken

1. Den **Explorer** öffnen (gelbes Ordner-Symbol unten in der Taskleiste
   oder **Windows-Taste + E**) und links auf **Downloads** klicken.
2. Die ZIP-Datei mit der **rechten** Maustaste anklicken.
3. **„Alle extrahieren…“** wählen.

![ZIP-Datei mit Alle extrahieren entpacken](bilder/06_zip_entpacken.svg)

4. Im nächsten Fenster nichts ändern, nur **„Extrahieren“** klicken.

![Dialog ZIP-komprimierte Ordner extrahieren](bilder/07_extrahieren.svg)

Es öffnet sich ein Ordner `Full-Reax.-Test-Bibliothek-ESP32-main` (oder
`Full-Reax.-Test-Bibliothek-ESP32`). Liegt darin **noch einmal** ein Ordner
mit diesem Namen, diesen doppelt anklicken. Du
bist richtig, wenn du `docs`, `examples`, `lcdlib`, `pc` und `tools` siehst.
Das ist ab jetzt der **Projektordner**.

> Tipp: Verschiebe den Projektordner nach **Dokumente** – dort findest du ihn
> in Thonny leichter wieder.

---

### Schritt 6: Thonny zum ersten Mal starten

1. **Windows-Taste** drücken, `thonny` tippen, **Enter**.
2. Beim ersten Start fragt Thonny nach der Sprache: **„Deutsch“** wählen.
3. **„Let's go!“** klicken.

![Thonny beim ersten Start: Sprache wählen](bilder/31_thonny_erststart.svg)

Thonny öffnet sich. Oben sind das Menü und die Knöpfe, in der Mitte schreibst
du Programme, unten in der **„Kommandozeile“** erscheinen Ausgaben und
Fehlermeldungen.

**Teil A ist fertig.** Er muss auf diesem PC nie wiederholt werden.

---

## Teil B – ESP32 vorbereiten

### Schritt 7: Verkabeln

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

> **Tipp:** Im Projektordner liegt **`schaltplan\Schaltplan-Maker.html`**.
> Doppelklicken, oben auf **„Beispiel: Reax-Test“** klicken – dann siehst
> du den ganzen Aufbau als Schaltplan. Mehr dazu: [SCHALTPLAN.md](SCHALTPLAN.md).

---

### Schritt 8: ESP32 anschließen

ESP32 mit dem USB-Kabel an den PC stecken.

**Prüfen, ob Windows ihn erkennt:**
1. Unten in der Taskleiste in das **Suchfeld 🔍 „Suche“** klicken (oder die
   **Windows-Taste** drücken).
2. **`Geräte-Manager`** eintippen.
3. Oben bei **„Höchste Übereinstimmung“** auf **„Geräte-Manager“** klicken.
4. Im Geräte-Manager **„Anschlüsse (COM & LPT)“** aufklappen (auf das **›**
   davor klicken).

![Geräte-Manager über die Windows-Suche öffnen und COM-Port finden](bilder/11_geraete_manager.svg)

Dort steht z. B. **„Silicon Labs CP210x USB to UART Bridge (COM3)“** oder
**„USB-SERIAL CH340 (COM5)“**. Dann ist alles gut – Geräte-Manager schließen.

**Steht dort „CP2102 USB to UART Bridge Controller“ mit gelbem Dreieck
unter „Andere Geräte“?** Dann fehlt der **Treiber** – Thonny findet den ESP32
so nicht. So installierst du ihn (einmal pro PC):

![Treiber fehlt: ESP32 unter „Andere Geräte“](bilder/11b_treiber_fehlt.svg)

1. Im Browser nach **„CP210x Universal Windows Driver“** suchen und bei
   **silabs.com** (Silicon Labs) die ZIP-Datei herunterladen.
2. Die ZIP-Datei im Ordner **Downloads** entpacken (Rechtsklick →
   **„Alle extrahieren…“** → **„Extrahieren“**, wie in Schritt 5).
3. Zurück im Geräte-Manager: **Rechtsklick** auf **„CP2102 USB to UART Bridge
   Controller“** → **„Treiber aktualisieren“**.
4. **„Auf meinem Computer nach Treibern suchen“** → **„Durchsuchen…“** → den
   entpackten Ordner (z. B. `Downloads\CP210x_Universal_Windows_Driver`)
   wählen → **„OK“** → **„Weiter“**.
5. Fertig, wenn Windows „Der Treiber wurde erfolgreich aktualisiert“ meldet.
   Der ESP32 steht jetzt unter **„Anschlüsse (COM & LPT)“** mit einer
   COM-Nummer.

Steht auf dem kleinen Chip neben dem USB-Anschluss **CH340** statt CP2102,
im Browser nach **„CH340 Driver WCH“** suchen, die Datei `CH341SER.EXE`
herunterladen, starten und **„INSTALL“** klicken.

**Gar kein Eintrag** (auch nicht unter „Andere Geräte“)? Ein anderes
USB-Kabel probieren – viele Kabel laden nur und übertragen keine Daten.

---

### Schritt 9: Thonny auf den ESP32 umstellen

Thonny startet Programme zuerst am PC. So stellst du es auf den ESP32 um:

1. Oben im Menü auf **„Werkzeuge“** klicken.
2. **„Optionen...“** wählen.

![Thonny: Werkzeuge, Optionen öffnen](bilder/32_thonny_menue.svg)

Im Fenster **„Thonny Extras“** auf den Reiter **„Interpreter“**:

1. Oben **„MicroPython (ESP32)“** wählen.
2. Bei „Port oder WebREPL“ deinen ESP32 wählen – mit der COM-Nummer aus
   Schritt 8, z. B. **„CP2102 USB to UART Bridge Controller (COM3)“**.
   „Versuche den Port automatisch zu erkennen“ geht meistens auch.
3. **Noch nicht OK klicken** – zuerst Schritt 10.

![Thonny: Interpreter MicroPython ESP32 wählen](bilder/21_thonny.svg)

---

### Schritt 10: MicroPython auf den ESP32 installieren (nur einmal)

MicroPython ist das „Betriebssystem“ für den ESP32, damit er Python-Programme
versteht.

Im selben Fenster auf den blauen Link **„MicroPython installieren oder
aktualisieren (esptool)“** klicken. Es öffnet sich ein Fenster (auf
Englisch):

1. **Target port:** deinen ESP32 wählen
2. **MicroPython family:** `ESP32` (steht auf dem Chip „ESP32-S3“ oder
   „ESP32-C3“, das entsprechende wählen)
3. **variant:** `Espressif • ESP32 / WROOM`
4. **version:** die vorgeschlagene (neueste) lassen
5. **„Install“** klicken

![Thonny: MicroPython auf den ESP32 installieren](bilder/33_thonny_esptool.svg)

Warten, bis **„Done!“** erscheint (etwa 1 Minute). Dann **„Close“** und im
Optionen-Fenster **„OK“**.

**Bleibt es hängen oder kommt ein Verbindungsfehler?** Noch einmal
„Install“ klicken und dabei die **BOOT-Taste** am ESP32 gedrückt halten, bis
es losgeht:

![ESP32-Board mit BOOT-Taste](bilder/13_esp32_boot.svg)

---

### Schritt 11: Prüfen, ob Thonny mit dem ESP32 verbunden ist

Unten in der **„Kommandozeile“** steht jetzt `MicroPython v1.…` und `>>>`.
Ganz unten rechts steht z. B. **„MicroPython (ESP32) • CP2102 USB to UART
Bridge Controller @ COM3“**.
Dort `print("Hallo")` eintippen und **Enter** drücken – der ESP32 antwortet
`Hallo`.

![Thonny ist mit dem ESP32 verbunden](bilder/34_thonny_verbunden.svg)

**Keine Verbindung?** Den roten **STOP**-Knopf oben drücken – Thonny verbindet
sich neu. Hilft das nicht: USB-Stecker kurz ziehen, wieder einstecken, STOP.

**Teil B ist fertig.** Für diesen ESP32 nie wieder nötig.

---

## Teil C – Bibliothek und Programme

### Schritt 12: lcdlib auf den ESP32 hochladen

Die Bibliothek `lcdlib` enthält alle Befehle für LCD, Tasten, Menüs,
Tastaturen und so weiter. Sie muss einmal auf den ESP32.

> ⚠️ **Nur den Ordner `lcdlib` hochladen – nicht den ganzen Projektordner!**
> Der Projektordner enthält auch Anleitungen, Bilder und Werkzeuge für den
> PC. Das ist viel zu viel für den kleinen Speicher des ESP32 – das
> Hochladen bricht dann mitten drin ab.

1. Den roten **STOP**-Knopf drücken, bis unten in der Kommandozeile **`>>>`**
   steht. So läuft auf dem ESP32 gerade nichts.
2. Oben im Menü auf **„Ansicht“** klicken und dann **„Dateien“** anklicken
   (dritte Zeile, nach „Assistent“ und „Ausnahme“).

   ![Thonny: Menü Ansicht → Dateien](bilder/35a_thonny_ansicht.svg)

   Links erscheinen zwei Bereiche: oben **„Dieser Computer“** (dein PC),
   unten **„MicroPython device“** (der ESP32).
3. Oben bei „Dieser Computer“ den **Projektordner öffnen** – Ordner doppelt
   anklicken öffnet sie, ein Klick auf den Pfad darüber springt zurück.
   Meistens geht es so:
   **Downloads** → **`Full-Reax.-Test-Bibliothek-ESP32-main`** → **noch
   einmal** **`Full-Reax.-Test-Bibliothek-ESP32-main`** (beim Entpacken
   entsteht der Ordner oft doppelt).
   Richtig bist du, wenn du **`docs`, `examples`, `lcdlib`, `pc`** und
   **`tools`** siehst.
4. **Genau den Ordner `lcdlib`** mit der **rechten** Maustaste anklicken →
   **„Upload nach /“**.

   ![Thonny: Ordner lcdlib auf den ESP32 hochladen](bilder/35_thonny_upload.svg)

5. Etwa eine Minute warten. Thonny zeigt dabei, welche Datei gerade kommt –
   die Namen müssen alle mit **`lcdlib\`** beginnen (z. B.
   `…\lcdlib\core\lcd.py`). Steht dort `docs\` oder `bilder\`, wird der
   falsche Ordner hochgeladen → **STOP** und unten
   [aufräumen](#wenn-das-hochladen-abbricht).

**Geklappt**, wenn unten bei „MicroPython device“ **`boot.py`** und
**`lcdlib`** stehen – sonst nichts:

![Thonny: lcdlib liegt auf dem ESP32](bilder/36_thonny_upload_fertig.svg)

> Fragt Thonny, ob vorhandene Dateien überschrieben werden sollen (z. B. bei
> einem Update der Bibliothek): mit **„Ja“** bzw. **„OK“** bestätigen.

#### Wenn das Hochladen abbricht

Die Meldung sieht so aus:

```
PROBLEM IN THONNY'S BACK-END: Exception while handling 'upload'
(thonny.plugins.micropython.mp_back.ProtocolError: Could not get raw-paste confirmation).
```

(statt `'upload'` steht manchmal `'prepare_upload'`.)

**Ursache 1 – der falsche Ordner wurde hochgeladen** (häufigster Fall).
Zu erkennen daran, dass in Thonnys Liste `docs\`, `bilder\` oder `.svg`
auftauchen. So räumst du auf:
1. **STOP** drücken, bis unten `>>>` steht.
2. Unten bei **„MicroPython device“** den falsch hochgeladenen Ordner
   (z. B. `Full-Reax.-Test-Bibliothek-ESP32-main`) mit **rechts** anklicken →
   **„Löschen“** → bestätigen. Danach steht dort nur noch `boot.py`.
3. Schritt 12 ab **Punkt 3** wiederholen – diesmal nur **`lcdlib`**.

**Ursache 2 – der ESP32 antwortet nicht.** Der Reihe nach probieren, nach
jedem Punkt nochmal „Upload nach /“:
1. **STOP** drücken und warten, bis unten **`>>>`** steht.
2. Unten in die **Kommandozeile** klicken, **Strg + C** drücken (beendet ein
   laufendes Programm), dann nochmal **STOP**.
3. Am ESP32 die **EN**-Taste (Reset) drücken, kurz warten, **STOP**.
4. **USB-Kabel ziehen**, 5 Sekunden warten, wieder einstecken, **STOP**.
   Andere Programme schließen, die den ESP32 benutzen (Arduino-IDE, ein
   zweites Thonny-Fenster).
5. Bricht es wieder ab: die Teile **einzeln** hochladen. Unten bei
   „MicroPython device“ mit Rechtsklick → **„Neuer Ordner“** den Ordner
   `lcdlib` anlegen und doppelt anklicken. Dann oben in `lcdlib` hinein und
   die Unterordner und Dateien nacheinander mit **„Upload nach …“**
   hochladen.
6. Hilft nichts davon: anderes USB-Kabel oder anderen USB-Anschluss am PC
   (keinen USB-Hub) nehmen und Thonny aktualisieren (thonny.org).

---

### Schritt 13: LCD-Adresse finden

**Worum geht es?** Das LCD und der ESP32 sprechen über zwei Leitungen (SDA
und SCL) miteinander. Jedes Gerät an diesen Leitungen hat eine eigene
Nummer, die **Adresse** – beim LCD meistens `0x27` oder `0x3F`. Damit das
Programm das LCD findet, muss es diese Nummer kennen. Das kleine Programm
**I2C-Scanner** fragt alle Nummern ab und zeigt, wer antwortet.

**Vorher:** LCD ist angeschlossen (Schritt 7), unten rechts steht
**„MicroPython (ESP32)“** und unten in der Kommandozeile **`>>>`** (sonst
**STOP** drücken).

1. Links oben bei **„Dieser Computer“** siehst du den Projektordner (wie in
   Schritt 12). Den Ordner **`examples`** **doppelt** anklicken, dann den
   Ordner **`einfach`** **doppelt** anklicken.

   ![Thonny: Ordner examples öffnen](bilder/37b_thonny_examples.svg)

   Jetzt stehen links die einfachen Beispielprogramme: `00_i2c_scanner.py`,
   `01_hallo_welt.py`, … (Die schweren liegen in `examples\schwer`.)
2. **`00_i2c_scanner.py`** **doppelt** anklicken. In der Mitte öffnet sich
   ein Reiter mit wenigen Zeilen Programm. **Nichts ändern.**
3. Oben auf den **grünen runden Knopf mit dem weißen Dreieck ▶** klicken
   (oder die Taste **F5**). Das Programm läuft jetzt auf dem ESP32.
4. **Unten in der Kommandozeile die Adresse ablesen:** unter
   `I2C-Geräte gefunden:` steht eine Zeile wie
   `0x27   PCF8574 (LCD-Adapter, Standard)`. Die Zahl ganz vorne
   (hier **`0x27`**) ist die Adresse – aufschreiben.

   ![Thonny: I2C-Scanner starten und Adresse ablesen](bilder/37c_thonny_scanner.svg)

**Was bedeutet das Ergebnis?**

| Kommandozeile zeigt | Bedeutung | Was tun? |
|---|---|---|
| `0x27   PCF8574 (LCD-Adapter, Standard)` | LCD gefunden, Standard-Adresse | nichts – alle Beispiele benutzen schon `0x27` → weiter mit Schritt 14 |
| `0x3F   PCF8574A (LCD-Adapter, Standard)` (oder eine andere Zahl mit „LCD-Adapter“) | LCD gefunden, andere Adresse | in jedem Beispiel vor dem Start `address=0x27` durch deine Zahl ersetzen, z. B. `address=0x3F` |
| zusätzlich `0x68   RTC DS3231/DS1307 (Uhrzeitmodul) …` oder `0x57   EEPROM …` | das ist das **Uhrzeitmodul** (Teil F), nicht das LCD | nichts – das LCD ist die Zeile mit „LCD-Adapter“ |
| `Keine I2C-Geräte gefunden.` | der ESP32 sieht das LCD nicht | USB ziehen, Kabel prüfen: SDA an GPIO 21, SCL an GPIO 22 (vertauscht?), GND an GND, VCC an VIN; dann neu einstecken, **STOP**, nochmal ▶ |

Fehlermeldungen der Bibliothek erscheinen ebenfalls unten in der
Kommandozeile und beginnen mit `LCD ERROR:` (beim Ton mit `TON-FEHLER:`, beim OLED mit `OLED-FEHLER:`) –
sie sagen, was zu tun ist.
Beispiel: Steht im Programm die falsche Adresse, kommt diese Meldung:

![Thonny: Ausgabe des I2C-Scanners und Fehlermeldung](bilder/38_thonny_meldungen.svg)

---

### Schritt 14: Hallo Welt

1. **`01_hallo_welt.py`** doppelt anklicken.
2. **▶** drücken.

![Thonny: Beispiel öffnen und starten](bilder/37_thonny_starten.svg)

Auf dem LCD erscheint:

![LCD zeigt LCD FUNKTIONIERT](bilder/16_lcd_hallo.svg)

**Leuchtet das LCD, zeigt aber nichts?** Mit einem kleinen Schraubendreher
am blauen Drehregler (Poti) hinten auf dem LCD-Adapter drehen – das ist der
Kontrast.

---

### Schritt 15: Menü mit Tasten

1. **`04_menue.py`** doppelt anklicken, **▶**.
2. Mit ↑ ↓ wählen, mit OK öffnen.
3. Beenden mit dem roten **STOP**-Knopf.

Die anderen Beispiele startest du genauso. Sie liegen in zwei Ordnern:
**`examples\einfach`** zum Anfangen, **`examples\schwer`** für mehr.
Was jedes Beispiel auf dem LCD zeigt, steht mit Bildern in
**[SKIZZEN.md](SKIZZEN.md)**.

| Ordner | Beispiel | Zeigt |
|---|---|---|
| einfach | `02_lcd_befehle.py` | alle normalen LCD-Befehle |
| einfach | `03_tasten.py` | Tasten abfragen |
| einfach | `06_zahlen.py` | Zahlentastatur |
| einfach | `18_uhr_einfach.py` | Uhrzeitmodul mit sechs Befehlen |
| einfach | `19_ton_ohne_lcd.py` | Ton ganz ohne LCD |
| einfach/ton | `1_piep.py` … `7_klingel.py` | Ton in winzigen Schritten: Piep, an/aus, Tonleiter, Sirene, Melodie, Klingel |
| einfach | `20_abspann.py` | Text läuft von unten nach oben |
| einfach | `21_reaktionstest.py` | kleiner Reaktionstest mit LED und Frühstart |
| schwer | `05_tastatur.py` | Buchstabentastatur |
| schwer | `07_formular.py` | mehrere Eingaben nacheinander |
| schwer | `08_seiten.py` | Seiten mit Live-Werten |
| schwer | `09_widgets.py` | Meldungen, Fortschritt, Ja/Nein … |
| schwer | `10_eigene_zeichen.py` | eigene Symbole |
| schwer | `12_sd_karte.py` | SD-Karte |
| schwer | `13_komplett_app.py` | alles zusammen |
| schwer | `15_einstellungen.py` | Werte direkt im Menü ändern |
| schwer | `16_ton.py` | Ton-Menü mit Melodien und Tastenklicks |

---

### Schritt 16: Eigenes Programm schreiben

1. Menü **„Datei“** → **„Neu“**.
2. Programm eintippen (oder ein Beispiel als Vorlage kopieren), z. B.:

```python
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("HALLO", lambda: lcdlib.message("HALLO!"))
menu.add("NAME", lambda: lcdlib.message(lcdlib.input_text("NAME") or "-"))
menu.run()
```

3. **▶** drücken. Beim ersten Mal fragt Thonny, wo gespeichert werden soll:
   **„Dieser Computer“** wählen und einen Namen wie `mein_menue.py` eingeben.

Ändern und wieder ▶ – so probierst du schnell aus. Alle Befehle stehen in
**[BEFEHLE.md](BEFEHLE.md)**.

> **Ausführlich Schritt für Schritt:** Wie du in einer leeren Datei ein
> Menü mit Untermenü, die Buchstabentastatur und die Zahlentastatur
> aufsetzt, zeigt **[MENUE_TASTATUR.md](MENUE_TASTATUR.md)** – mit
> LCD-Bildern zu jedem Schritt.

---

### Schritt 17: Programm beim Einschalten automatisch starten

Bisher läuft dein Programm nur, solange Thonny es startet. Damit der ESP32 es
**von selbst** startet – auch ohne PC, z. B. am USB-Netzteil –, muss es auf
dem ESP32 als **`main.py`** gespeichert sein.

1. Dein Programm im Editor öffnen.
2. Menü **„Datei“** → **„Speichern unter ...“**.
3. **„MicroPython device“** wählen.
4. Als Dateiname **`main.py`** eingeben → **OK**.

![Thonny: Programm als main.py auf dem ESP32 speichern](bilder/39_thonny_main.svg)

Zum Testen die **EN**-Taste am ESP32 drücken oder ihn an ein USB-Netzteil
stecken.

- **Später ändern:** unten bei „MicroPython device“ `main.py` doppelt
  anklicken, ändern, **Strg + S** – gespeichert wird direkt auf dem ESP32.
- **Autostart entfernen:** `main.py` bei „MicroPython device“ mit der rechten
  Maustaste anklicken → **„Löschen“**.
- Solange Thonny verbunden ist, hält es ein laufendes `main.py` an, damit du
  arbeiten kannst. Das ist normal.

---

## Teil D – Messwerte per WLAN an Excel senden

Der ESP32 misst und sendet, der PC empfängt und schreibt eine Excel-Datei.
Der **Empfänger** `pc\receiver.py` läuft **auf dem PC**, das Sendeprogramm
**auf dem ESP32**. Thonny kann immer nur eins von beiden – deshalb wird
umgeschaltet: **unten rechts** auf den Interpreter-Namen klicken und
**„Lokales Python 3“** (= PC) oder **„MicroPython (ESP32)“** wählen.

### Schritt 18: WLAN → Excel

**1. IP-Adresse des PCs herausfinden**
- Unten rechts **„Lokales Python 3“** wählen.
- Bei „Dieser Computer“ den Ordner `pc` öffnen, **`receiver.py`** doppelt
  anklicken, **▶**.
- In der Kommandozeile steht z. B. `ip="192.168.178.50", port=5000`. Diese
  Zeile notieren.
- Fragt die **Windows-Firewall** nach: Haken bei „Private Netzwerke“ lassen
  → **„Zugriff zulassen“**.

![Windows-Firewall: Zugriff zulassen](bilder/19_firewall.svg)

- **STOP** drücken.

> Ist das WLAN zu Hause in Windows als „Öffentliches Netzwerk“ eingestellt,
> kommen keine Daten an. Umstellen: **Einstellungen → Netzwerk und Internet →
> WLAN → (dein WLAN) → Netzwerkprofiltyp: Privat**.

**2. Sendeprogramm auf den ESP32**
- Unten rechts **„MicroPython (ESP32)“** wählen.
- `examples\schwer\11_wlan_transfer.py` öffnen. WLAN-Name, Passwort und die IP aus
  Teil 1 eintragen:
  ```python
  transfer.connect("MeinWLAN", "MeinPasswort")
  transfer.configure(ip="192.168.178.50", port=5000)
  ```
- Wie in Schritt 17 als **`main.py`** auf dem ESP32 speichern.

**3. Empfänger starten und messen**
- Unten rechts wieder **„Lokales Python 3“** wählen, `receiver.py` öffnen,
  **▶**.
- Am ESP32 die **EN**-Taste drücken. Das Programm startet, verbindet sich mit
  dem WLAN und sendet. Die Messwerte erscheinen in Thonnys Kommandozeile.

**4. In Excel ansehen**
- **STOP** drücken, dann im Explorer im Ordner `pc` die Datei
  **`messdaten.csv`** doppelt anklicken:

![messdaten.csv in Excel](bilder/20_excel.svg)

> Excel nicht offen lassen, während der Empfänger läuft – Excel sperrt die
> Datei. Erst STOP, dann Excel öffnen.

**5. Ganze Listen senden (je Liste eine Spalte)**
Werte, die du mit `lcdlib.Liste(...)` gesammelt hast, schickt
`lcdlib.send_lists()` auf einmal. Sie landen im Ordner `pc` in
**`listen.csv`**: jede Liste eine Spalte, die Werte untereinander.
```python
zeiten = lcdlib.Liste("Reaktionszeit")
zeiten.add(253)
lcdlib.send_lists()        # z. B. als Menüpunkt "Daten an Excel"
```
Mehr dazu: [BEFEHLE.md → Listen](BEFEHLE.md#listen--dauerhaft-speichern-und-an-excel-senden).

Der ESP32 kann nur **2,4-GHz-WLAN** (nicht 5 GHz).

---

## Teil E – Ton mit Lautsprecher (optional)

### Schritt 19: Lautsprecher anschließen und Töne abspielen

> **Wichtig:** Einen Lautsprecher **nie direkt** an einen Pin des ESP32
> anschließen – das kann den ESP32 kaputt machen. Immer ein Verstärkermodul
> dazwischen.

**1. Verkabeln** – empfohlen ist das Verstärkermodul **MAX98357A** (ca. 3–6 €)
mit einem normalen Lautsprecher (4–8 Ω). ESP32 vorher vom USB-Kabel trennen.

| MAX98357A | ESP32 |
|---|---|
| VIN | 5V (VIN) |
| GND | GND |
| BCLK | GPIO 14 |
| LRC | GPIO 13 |
| DIN | GPIO 4 |
| + und − | an den Lautsprecher |

Andere Möglichkeiten (kleiner Verstärker PAM8403, Transistor oder
Piezo-Summer): [HARDWARE.md → Ton](HARDWARE.md#ton-lautsprecher).

**2. Ausprobieren**
- ESP32 wieder anschließen, unten rechts **„MicroPython (ESP32)“** wählen.
- Auf dem ESP32 muss der Ordner `lcdlib/sound` sein. Hast du lcdlib vor
  dem Einbau des Tons hochgeladen, Schritt 12 einmal wiederholen.
- **Datei → Neu**, diesen Text hineinkopieren und **▶** drücken:
  ```python
  from lcdlib import sound

  sound.init(bclk=14, lrc=13, din=4)   # mit PAM8403/Transistor/Piezo: sound.init(pin=4)
  sound.beep()
  sound.effect("ok", wait=True)
  sound.play("C4 E4 G4 C5:2", wait=True)
  ```
- Es piept, dann kommt ein kurzer „OK“-Ton und eine kleine Melodie.
- Zu leise oder zu laut? `sound.init(bclk=14, lrc=13, din=4, volume=4)` –
  von 0 (still) bis 10 (laut).

**3. Komplettes Beispiel** – `examples\schwer\16_ton.py` öffnen und **▶**: ein Menü
mit Piep, Tonleiter, Klingelton, allen eingebauten Tönen und
Lautstärke-Regler. Jede Taste macht einen leisen Klick.
In `16_ton.py` steht `sound.init(pin=4)`. Mit dem MAX98357A die Zeile darunter
benutzen (das `#` davor entfernen und vor die andere Zeile setzen).

**4. Eigene Töne in deinem Programm**

Am einfachsten mit Piezo oder PAM8403/Transistor (wie bei Arduino):
```python
from lcdlib import tone, noTone

LAUTSPRECHER = 4                  # Pin festlegen
tone(LAUTSPRECHER, 440)           # Dauerton 440 Hz
noTone(LAUTSPRECHER)              # aus
tone(LAUTSPRECHER, 1000, 200)     # 1000 Hz für 200 Millisekunden
```

Mit `sound` geht noch mehr:
```python
sound.play("C4 D4 E4 F4 G4:2")        # Melodie, läuft im Hintergrund weiter
sound.play_wav("/sd/ding.wav")        # WAV-Datei von der SD-Karte (nur MAX98357A)
sound.feedback()                      # Klick bei jedem Tastendruck
```
Alle Befehle und wie man Melodien schreibt: [BEFEHLE.md → Ton](BEFEHLE.md#13-ton--from-lcdlib-import-sound-und-piezo).

> Melodien laufen weiter, solange dein Programm Menüs, `lcdlib.update()` oder
> `lcdlib.sleep_ms()` benutzt. Mit `time.sleep()` stockt der Ton – dann
> lieber `lcdlib.sleep_ms(1000)` statt `time.sleep(1)` schreiben.

---

## Teil F – Uhrzeitmodul (optional)

Der ESP32 vergisst die Uhrzeit, sobald er keinen Strom hat. Ein
**Uhrzeitmodul** (RTC) mit Knopfzelle läuft weiter – Messwerte auf der
SD-Karte bekommen so immer Datum und Uhrzeit.

### Schritt 20: Uhrzeitmodul anschließen und stellen

**1. Verkabeln** – empfohlen ist ein **DS3231**-Modul (ca. 2–5 €, Knopfzelle
einsetzen). ESP32 vorher vom USB-Kabel trennen. Das Modul kommt **an
dieselben Pins wie das LCD** – die Kabel einfach mit auf die Steckplatine
stecken:

| Uhrzeitmodul | kleines DS3231-Modul | ESP32 |
|---|---|---|
| VCC | **+** | 3V3 |
| GND | **−** | GND |
| SDA | **D** | GPIO 21 (wie beim LCD) |
| SCL | **C** | GPIO 22 (wie beim LCD) |
| | **NC** | nichts (frei lassen) |

**2. Prüfen** – ESP32 anschließen, unten rechts **„MicroPython (ESP32)“**.
`examples\einfach\00_i2c_scanner.py` öffnen und **▶**. In der Kommandozeile
erscheint jetzt zusätzlich `0x68` (DS3231/DS1307) oder `0x51` (PCF8563).

**3. Uhr stellen** – `examples\schwer\17_uhr.py` öffnen und **▶**.
- Bei einem neuen Modul erscheint **„UHR STELLEN!“** und danach das Stellen:
  **↑ ↓** ändert die Zahl, **OK** springt zum nächsten Feld
  (Tag → Monat → Jahr → Stunde → Minute). **OK** bei der Minute speichert.
- Danach zeigt das LCD Wochentag, Datum, Uhrzeit und (beim DS3231) die
  Temperatur. **OK** öffnet das Menü zum Nachstellen.
- Geklappt, wenn: Du den ESP32 vom USB-Kabel trennst, wieder anschließt,
  `17_uhr.py` startest – und die Uhrzeit stimmt immer noch.

**4. In deinem Programm** – sechs einfache Befehle:
```python
from lcdlib import rtc

rtc.seth(14)        # Stunde stellen
rtc.setm(30)        # Minute stellen
rtc.sets(0)         # Sekunde stellen

h = rtc.geth()      # Stunde lesen
m = rtc.getm()      # Minute lesen
s = rtc.gets()      # Sekunde lesen
```
Zum Ausprobieren: `examples\einfach\18_uhr_einfach.py` öffnen und **▶**. Die Uhr
nur **einmal** stellen – danach merkt sich das Modul die Zeit.
Nach dem ersten `rtc`-Befehl schreibt auch `sd.log(...)` die richtige Uhrzeit.
Sommer- und Winterzeit werden automatisch umgestellt.
Alle Befehle: [BEFEHLE.md → Uhrzeitmodul](BEFEHLE.md#14-uhrzeitmodul--from-lcdlib-import-rtc).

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
| Programm **ändern** | [Schritt 2–3](#schritt-2-thonny-herunterladen) Thonny installieren, [6](#schritt-6-thonny-zum-ersten-mal-starten) Sprache, [9](#schritt-9-thonny-auf-den-esp32-umstellen) „MicroPython (ESP32)“ wählen (**OK**, kein Install) – dann unten bei „MicroPython device“ `main.py` doppelt anklicken, ändern, **Strg + S** | ca. 10 Min. |
| **WLAN → Excel** auf dem neuen PC | wie oben, dazu Projekt-ZIP ([Schritt 4–5](#schritt-4-projekt-herunterladen)) für den Ordner `pc`, Firewall erlauben und **neue IP eintragen** (siehe unten) | ca. 15–20 Min. |
| ESP32 wird nicht erkannt | USB-Treiber ([Schritt 8](#schritt-8-esp32-anschließen)) | + ca. 10 Min. |

**Nicht noch einmal nötig:** MicroPython installieren, `lcdlib` hochladen,
verkabeln – das ist alles schon auf bzw. am ESP32.

### Achtung beim WLAN-Empfänger: neue IP-Adresse

Jeder Computer hat im WLAN eine **eigene IP-Adresse**. Der ESP32 sendet aber
weiter an die IP des alten Computers. Deshalb:

1. Am neuen PC `receiver.py` starten (Schritt 18, Teil 1) und die IP ablesen.
2. Auf „MicroPython (ESP32)“ umstellen, bei „MicroPython device“ `main.py`
   doppelt anklicken, die IP ändern, **Strg + S**:
   ```python
   transfer.configure(ip="192.168.178.61", port=5000)
   ```
3. ESP32 neu starten (**EN**-Taste).

Auch ein **anderes WLAN** (z. B. in der Schule statt zu Hause) muss in
`main.py` eingetragen werden: `transfer.connect("WLAN-Name", "Passwort")`.

### Tipp: Dein Programm sichern

Hebe eine Kopie von `main.py` **außerhalb** des ESP32 auf – auf einem
USB-Stick, in der Cloud oder auf GitHub:

bei „MicroPython device“ `main.py` mit der rechten Maustaste anklicken →
**„Download nach …“**.

Hat dein Programm weitere eigene Dateien auf dem ESP32 (z. B.
`einstellungen.json` oder eigene `.py`-Dateien), diese genauso sichern.

### Ein neuer ESP32 mit deinem gesicherten Programm

Ist der ESP32 kaputt oder willst du einen zweiten bauen: Mit der gesicherten
`main.py` ist er in **etwa 10 Minuten** fertig:

1. MicroPython installieren → [Schritt 9–10](#schritt-9-thonny-auf-den-esp32-umstellen)
2. lcdlib hochladen → [Schritt 12](#schritt-12-lcdlib-auf-den-esp32-hochladen)
3. gesicherte `main.py` in Thonny öffnen und auf dem ESP32 speichern →
   [Schritt 17](#schritt-17-programm-beim-einschalten-automatisch-starten)

Danach den neuen ESP32 genauso verkabeln wie den alten – Pins und Adresse
stehen oben in deiner `main.py`.

---

# Nachschlagen

### Die wichtigsten Knöpfe und Tasten in Thonny

| Knopf / Taste | Wirkung |
|---|---|
| grüner **▶** / **F5** | Programm aus dem Editor auf dem ESP32 starten |
| roter **STOP** / **Strg + F2** | Programm beenden, Verbindung neu aufbauen |
| **Strg + S** | speichern (dort, wo die Datei herkommt: PC oder ESP32) |
| **Strg + Umschalt + S** | „Speichern unter …“ (z. B. als `main.py` auf den ESP32) |
| unten rechts auf den Interpreter-Namen klicken | zwischen ESP32 und PC („Lokales Python 3“) umschalten |
| „Ansicht“ → „Dateien“ | Dateien von PC und ESP32 anzeigen |
| Rechtsklick → „Upload nach /“ | Datei/Ordner vom PC auf den ESP32 |
| Rechtsklick → „Download nach …“ | Datei vom ESP32 auf den PC |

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
from lcdlib import tone, noTone                 # Ton wie Arduino: tone(pin, Hz, ms)
from lcdlib import Liste, send_lists            # gespeicherte Listen, an Excel senden

# --- Zusatzmodule ---------------------------------------------------------
import lcdlib.transfer as transfer              # WLAN + Senden an den PC
from lcdlib import transfer                     # gleichwertig
from lcdlib import sd                           # SD-Karte, Dateien, CSV
from lcdlib import sound                        # Ton: Piep, Melodien, WAV
from lcdlib import rtc                          # Uhrzeitmodul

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

Thonnys eigene Meldungen sind teilweise auf Englisch.

**Tipp – Fehler automatisch erklären lassen:** Ganz unten im Programm statt
`Hauptmenü()` schreiben:

```python
lcdlib.run(Hauptmenü, globals())
```

Stürzt das Programm ab, steht in der Kommandozeile unter dem Fehler ein
Kasten **FEHLER-HILFE** mit der Zeile, der Bedeutung und was du ändern
musst – bei Tippfehlern auch „Meintest du …?“. Alle Fehler mit Lösung:
**[FEHLER.md](FEHLER.md)**.

**Verbindung und Thonny**

| Meldung / Problem | Lösung |
|---|---|
| `Could not connect` / `Device is busy or does not respond` | roten **STOP**-Knopf drücken; USB kurz ziehen; andere Programme mit Verbindung zum ESP32 (z. B. Arduino-IDE) schließen |
| `Couldn't find the device automatically` | in Schritt 9 den Port von Hand wählen |
| `Could not get raw-paste confirmation` (beim Hochladen) | Nur **`lcdlib`** hochladen, nicht den ganzen Projektordner; sonst STOP, Strg + C, EN-Taste, USB neu einstecken → [Wenn das Hochladen abbricht](#wenn-das-hochladen-abbricht) |
| Kein ESP32 in der Port-Liste | Datenkabel und Treiber → [Schritt 8](#schritt-8-esp32-anschließen) |
| MicroPython-Installation bleibt hängen | BOOT-Taste gedrückt halten → [Schritt 10](#schritt-10-micropython-auf-den-esp32-installieren-nur-einmal) |
| ▶ startet das Programm am PC statt auf dem ESP32 | unten rechts steht „Lokales Python 3“ → auf „MicroPython (ESP32)“ umstellen |
| `ImportError: no module named 'lcdlib'` | Schritt 12: `lcdlib` muss unten bei „MicroPython device“ stehen |
| `MemoryError` | Programm ist sehr groß → kompilierte Version, siehe [Anleitung für Fortgeschrittene](ANLEITUNG_CMD.md#schritt-14-lcdlib-auf-den-esp32-kopieren) |

**LCD und Tasten**

| Problem | Lösung |
|---|---|
| `LCD ERROR: ... Keine I2C-Geräte am Bus` | SDA/SCL vertauscht? GND verbunden? Pins in `init()` richtig? |
| `LCD ERROR: Adresse 0x27 nicht gefunden. Gefunden: 0x3F` | Adresse aus Schritt 13 übernehmen: `init(address=0x3F)` |
| LCD leuchtet, zeigt aber nichts | Kontrast-Poti am Adapter drehen; LCD mit 5 V versorgen |
| Nur schwarze Kästchen in Zeile 1 | LCD wird nicht angesprochen → Verkabelung/Adresse prüfen |
| Wirre Zeichen / Beleuchtung falsch | Adapter anders verdrahtet → `init(pin_map="ALT")` oder `backlight_active_low=True` |
| Ä/Ö/Ü falsch, ä/ö/ü richtig | normal, wenn schon 8 eigene Zeichen belegt sind; ROM prüfen: `init(rom="A02")` |
| Tasten reagieren nicht | `lcdlib.buttons(...)` aufgerufen? Taster gegen GND? In eigenen Schleifen `lcdlib.update()` aufrufen |
| Taste löst doppelt aus | `lcdlib.set_debounce(50)` erhöhen |
| `LCD ERROR: Keine Antwort vom LCD` mitten im Betrieb | Wackelkontakt/zu lange Kabel; `init(i2c_freq=100000)` |
| `Tastatur-Layout ist breiter als das LCD` | eigenes Layout kürzer machen; auf 8×2 nutzt lcdlib automatisch ein 8-Spalten-Layout |

**WLAN, Excel, SD-Karte**

| Problem | Lösung |
|---|---|
| `FALSCHES PASSWORT` / `WLAN NICHT GEFUNDEN` | Name/Passwort prüfen; der ESP32 kann nur **2,4-GHz**-WLAN |
| Empfänger bekommt nichts | gleiches WLAN? IP richtig? Firewall „Zugriff zulassen“? Netzwerk auf „Privat“? |
| `Port 5000 schon belegt?` | Empfänger läuft schon (STOP drücken) |
| Excel zeigt alte Daten / Datei gesperrt | Excel schließen, bevor der Empfänger läuft |
| `Keine SD-Karte gefunden` | Pins prüfen, Karte FAT32, Modul mit 5 V wenn es einen Regler hat |
| `SD-Karte ist voll` / `Datei ... nicht gefunden` | lcdlib übersetzt die rohen `OSError`-Nummern in verständliche Sätze |

Fehlermeldungen von lcdlib beginnen mit `LCD ERROR:` (beim Ton mit
`TON-FEHLER:`, beim OLED `OLED-FEHLER:`) und sagen, was zu tun ist. Jede Meldung mit Lösung steht in
[FEHLER.md](FEHLER.md). Wer lieber eine Ausnahme statt einer Bildschirmmeldung möchte:
`lcdlib.init(..., errors="raise")`.

---

**Ohne ESP32 ausprobieren:** Speichere dein Programm auf dem PC und ziehe die
`.py`-Datei im Explorer mit der Maus auf `tools\simulator_windows.bat` (im
Ordner der Bibliothek). Dann siehst du das LCD im schwarzen Fenster und
bedienst es mit den Pfeiltasten und Enter; darunter steht, ob deine LED an ist
und welcher Ton läuft. `q` beendet.

**Oder im Browser:** Öffne `simulator.html` (liegt ganz oben im Ordner der
Bibliothek) mit Chrome oder Edge. Links baust du deine Schaltung zusammen: mit
„+ Bauteil“ LED, Taster, LCD usw. hinzufügen, dann auf den runden Anschluss am
Bauteil und danach auf den Pin am ESP32 klicken. Rechts lädst du mit
„Datei öffnen“ deinen Code und drückst ▶ Start. Fehler stehen mit Erklärung in
der Konsole darunter. Für den Reax-Test gibt es unter „Fertiger Aufbau“ die
Verkabelung schon fertig.

**Für Fortgeschrittene:** Alles geht auch ohne Thonny mit Befehlen in der
Eingabeaufforderung – dazu der Simulator (LCD am PC ohne ESP32), die
kompilierte Version und die automatischen Tests:
**[ANLEITUNG_CMD.md](ANLEITUNG_CMD.md)**. Für diese Anleitung brauchst du das
nicht.

Die Bilder dieser Anleitung erzeugt `tools/anleitung_bilder.py`.
