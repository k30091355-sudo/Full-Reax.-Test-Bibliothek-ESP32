# Schaltplan-Maker

Mit dem Schaltplan-Maker zeichnest du deinen Aufbau am PC, bevor du ihn
steckst. Er prüft typische Fehler und schreibt dir den passenden
lcdlib-Code mit genau deinen Pins.

![Schaltplan-Maker mit dem Beispiel „Reax-Test“](bilder/schaltplan_maker.png)

## Öffnen

1. Im entpackten Projektordner den Ordner **`schaltplan`** öffnen.
2. **`Schaltplan-Maker.html`** doppelklicken – die Datei öffnet sich im
   Browser (Edge, Chrome, Firefox).

Es wird nichts installiert und kein Internet gebraucht.

## Bauteile

| Bauteil | Anschlüsse |
|---|---|
| ESP32 (DevKit, 30 Pins) | alle Pins wie auf dem Board |
| LCD mit I²C | GND, VCC, SDA, SCL |
| Taster | 2 Beine (eins an GPIO, eins an GND) |
| Widerstand | 2 Beine, Wert einstellbar |
| LED | + (Anode, langes Bein) und − (Kathode, kurzes Bein) |
| Lautsprecher | + und − (nur über Verstärker!) |
| Verstärker MAX98357A | LRC, BCLK, DIN, GAIN, SD, GND, VIN, Ausgang + / − |
| Piezo-Summer | + und − |
| Uhrzeitmodul (DS3231, DS1307, PCF8563) | GND, VCC, SDA, SCL, SQW |
| Uhrzeit (für Pi) – kleines DS3231-Modul (z. B. HW-022) | + → 3V3, D → GPIO21, C → GPIO22, NC frei lassen, − → GND |
| SD-Kartenmodul | GND, VCC, MISO, MOSI, SCK, CS |
| Abzweigpunkt ● | ein Punkt, an dem beliebig viele Kabel zusammenkommen |
| Masse (GND), 3,3 V, 5 V | Symbole – alle gleichen Symbole sind automatisch verbunden, auch mit dem passenden ESP32-Pin |

## Bedienung

- **Bauteil einfügen:** links anklicken – es erscheint in der Mitte.
- **Verschieben:** Bauteil mit der Maus ziehen.
- **Kabel:** auf einen Pin ○ klicken, dann auf einen zweiten Pin.
  `Esc` bricht ab.
- **Kabelverlauf ändern:** Kabel anklicken und den runden Griff ziehen.
- **Abzweig (Verzweigung):** beim Kabelziehen statt auf einen Pin auf ein
  anderes Kabel klicken – dort entsteht ein Abzweigpunkt ●. Oder Kabel
  anklicken → rechts **„Abzweig hinzufügen“**. Einen Abzweigpunkt anklicken
  und nochmal klicken = weiteres Kabel von dort ziehen; ziehen = verschieben.
  Wird ein Abzweigpunkt mit genau zwei Kabeln gelöscht, werden sie wieder
  ein Kabel.
- **Umstecken:** Kabel anklicken und ein Ende (blauer Kreis) auf einen
  anderen Pin ziehen – oder rechts bei *Anfang*/*Ende* den Pin auswählen.
- **Knickpunkte:** Doppelklick aufs Kabel setzt einen Knickpunkt ■, den man
  frei ziehen kann. Doppelklick auf den Knickpunkt entfernt ihn.
- **Form:** rechts *Rechtwinklig* oder *Gerade* (schräge Linie).
  **„Verlauf zurücksetzen“** entfernt alle Knickpunkte.
- **Eigenschaften** (rechts): Name, Widerstandswert, LED-Farbe,
  Tasten-Funktion (HOCH, RUNTER, LINKS, RECHTS, OK), LCD-Größe und
  -Adresse, Chip des Uhrzeitmoduls, Kabelfarbe.
- **Tasten:** `R` drehen · `Entf` löschen · `Strg+D` verdoppeln ·
  `Strg+Z` rückgängig · `Strg+Y` wiederholen · Mausrad = Zoom ·
  leere Fläche ziehen = verschieben.
- **„Beispiel: Reax-Test“** lädt den kompletten Aufbau mit den
  Standard-Pins aus [HARDWARE.md](HARDWARE.md): LCD, 5 Taster,
  Uhrzeitmodul, SD-Karte, Verstärker mit Lautsprecher und LED.

## Reiter rechts

| Reiter | Inhalt |
|---|---|
| Eigenschaften | Einstellungen des ausgewählten Bauteils und seine Anschlüsse |
| Verbindungen | Liste „Bauteil-Pin → ESP32-Pin“ zum Nachstecken |
| Prüfen | Fehler und Hinweise, z. B. LED ohne Vorwiderstand, Lautsprecher direkt am GPIO, Kurzschluss 3V3–GND, GPIO 34–39 als Ausgang, Boot-Pins, fehlende Stromversorgung |
| Code | Fertiger lcdlib-Code (`lcdlib.init`, `lcdlib.buttons`, `rtc.init`, `sd.init`, `sound.init`, LEDs) zum Kopieren in Thonny |

## Speichern

- Der Plan wird automatisch im Browser gemerkt.
- **Speichern** legt eine Datei `schaltplan.json` an, **Öffnen** lädt sie
  wieder.
- **Bild (PNG)** und **SVG** speichern den Schaltplan als Bild,
  **Drucken** druckt nur den Plan.

> Die Prüfung findet typische Fehler, ersetzt aber nicht den Blick ins
> Datenblatt. Im Zweifel gilt [HARDWARE.md](HARDWARE.md).
