# Skizzen und Code-Beispiele

Alle Bildschirme auf dieser Seite wurden **automatisch erzeugt**: Der Code darüber lief im LCD-Emulator (`tools/fake_machine.py`), der die echten I²C-Bytes wie ein HD44780-LCD auswertet. Die Skizzen zeigen also genau, was das LCD anzeigen würde.

Neu erzeugen: `python tools/skizzen.py`

Zeichen in den Skizzen: `▲` = hell hinterlegte Taste (Markierung), `◄×` = Löschtaste, `␣` = Leerzeichen-Taste, `→` Menü-Pfeil, `↑ ↓` = es gibt mehr Einträge.

Alle Beispiele beginnen mit:

```python
import lcdlib
lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
```


---

## 1. Normale LCD-Befehle

Text, Position, Ausrichtung, Zahlen und Umlaute – ohne Menüs, wie bei einer klassischen LCD-Bibliothek.

### Erster Text (20×4)

```python
lcdlib.print_at(0, 0, "LCD FUNKTIONIERT")
lcdlib.print_at(0, 1, "Grüße aus München!")
lcdlib.print_at(0, 2, "ÄÖÜ äöü ß 23°C")
lcdlib.print_center(3, "MITTE")
```

*Ergebnis*
```
┌────────────────────┐
│LCD FUNKTIONIERT    │
│Grüße aus München!  │
│ÄÖÜ äöü ß 23°C      │
│       MITTE        │
└────────────────────┘
```

### Dasselbe auf 16×2 (16×2)

```python
lcdlib.print_at(0, 0, "LCD FUNKTIONIERT")
lcdlib.print_at(0, 1, "Grüße aus Köln!")
```

*Ergebnis*
```
┌────────────────┐
│LCD FUNKTIONIERT│
│Grüße aus Köln! │
└────────────────┘
```

### Zahlen und Ausrichtung (20×4)

```python
temperatur = 22.456
lcdlib.print_line(0, "MESSWERTE")
lcdlib.print_at(0, 1, "TEMP: {:.1f}°C".format(temperatur))
lcdlib.print_number(1234.5, decimals=2, x=0, y=2, width=10)
lcdlib.print_right(3, "rechtsbündig")
```

*Ergebnis*
```
┌────────────────────┐
│MESSWERTE           │
│TEMP: 22.5°C        │
│   1234.50          │
│        rechtsbündig│
└────────────────────┘
```

### Langer Text mit Umbruch (20×4)

```python
lcdlib.print_wrap("Dieser lange Text wird automatisch wortweise umgebrochen.")
```

*Ergebnis*
```
┌────────────────────┐
│Dieser lange Text   │
│wird automatisch    │
│wortweise           │
│umgebrochen.        │
└────────────────────┘
```

### Cursor sichtbar (20×4)

```python
lcdlib.print_at(0, 0, "Eingabe:")
lcdlib.set_cursor(9, 0)
lcdlib.cursor_on()
lcdlib.cursor_blink(True)
```

*Ergebnis*
```
┌────────────────────┐
│Eingabe:            │
│                    │
│                    │
│                    │
└────────────────────┘
Cursor: Spalte 10, Zeile 1 (blinkt)
```


---

## 2. Eigene Zeichen und Symbole

Bis zu 8 eigene Zeichen gleichzeitig. Die eingebauten Symbole werden automatisch verwaltet.

### Eigenes Zeichen (Herz) und eingebaute Symbole (20×4)

```python
lcdlib.create_char(0, [0, 10, 31, 31, 14, 4, 0, 0])
lcdlib.print_at(0, 0, "Ich ")
lcdlib.write_char(0)
lcdlib.print(" ESP32")
lcdlib.icon("wifi", 0, 1)
lcdlib.icon("bell", 2, 1)
lcdlib.icon("lock", 4, 1)
lcdlib.icon("check", 6, 1)
lcdlib.temperature(21.5, 0, 2, label="RAUM")
lcdlib.battery(75, x=15, y=2, show_percent=False)
```

*Ergebnis*
```
┌────────────────────┐
│Ich ♥ ESP32         │
│≈ ♪ ▣ ✓             │
│RAUM 21.5°C    ▯    │
│                    │
└────────────────────┘
```


---

## 3. Auswahlmenüs

↑/↓ wählen, OK oder → öffnen, ← zurück. Untermenüs bekommen automatisch Zurück.

### Hauptmenü (20×4)

```python
einstellungen = lcdlib.Menu("EINSTELLUNGEN")
einstellungen.add("HELLIGKEIT")
einstellungen.add("SPRACHE")

menu = lcdlib.Menu("HAUPTMENÜ")
menu.add("EINSTELLUNGEN", einstellungen)
menu.add("SENSOREN")
menu.add("WLAN", status="AN")
menu.add("SD-KARTE")
menu.add("INFO")
menu.add("BEENDEN", lambda: lcdlib.EXIT)
menu.run()
```

*Start*
```
┌────────────────────┐
│     HAUPTMENÜ      │
│→EINSTELLUNGEN      │
│ SENSOREN           │
│ WLAN            AN↓│
└────────────────────┘
```

*Zweimal ↓ – unten erscheint ↓ (es gibt mehr)*
```
┌────────────────────┐
│     HAUPTMENÜ      │
│ EINSTELLUNGEN      │
│ SENSOREN           │
│→WLAN            AN↓│
└────────────────────┘
```

*Untermenü mit automatischem Zurück*
```
┌────────────────────┐
│   EINSTELLUNGEN    │
│ HELLIGKEIT         │
│ SPRACHE            │
│→Zurück             │
└────────────────────┘
```

### Menü auf 16×2 (16×2)

```python
menu = lcdlib.Menu()              # ohne Titel = ohne Überschrift
menu.add("TEMPERATUR")
menu.add("FEUCHTE")
menu.add("Zurück", lambda: lcdlib.EXIT)
menu.run()
```

*Ohne Titel: beide Zeilen sind Menüpunkte*
```
┌────────────────┐
│ TEMPERATUR     │
│→FEUCHTE       ↓│
└────────────────┘
```

### Seitenmodus (20×4)

```python
menu = lcdlib.Menu("LISTE", mode="page")
for i in range(1, 8):
    menu.add("PUNKT {}".format(i))
menu.run()
```

*← / → blättert seitenweise, rechts oben die Seite*
```
┌────────────────────┐
│LISTE            2/3│
│→PUNKT 4            │
│ PUNKT 5            │
│ PUNKT 6            │
└────────────────────┘
```

### Werte direkt im Menü (20×4)

```python
menu = lcdlib.Menu("EINSTELLUNGEN")
menu.add_toggle("WLAN", True)
menu.add_list("MODUS", ["AUTO", "MANUELL", "AUS"])
menu.add_range("HELLIGKEIT", 50, 0, 100, step=10, unit="%")
menu.add("SPEICHERN", lambda: lcdlib.EXIT)
menu.run()
print(menu.values())
```

*MODUS → MANUELL, HELLIGKEIT → 70 %*
```
┌────────────────────┐
│   EINSTELLUNGEN    │
│ WLAN            AN │
│ MODUS      MANUELL │
│→HELLIGKEIT     70%↓│
└────────────────────┘
```


---

## 4. Buchstabentastatur

Die ausgewählte Taste ist hell hinterlegt. ␣ = Leerzeichen, ◄× = Löschen, <-- zurück, --> fertig.

### Name eingeben (20×4)

```python
name = lcdlib.input_text("NAME", max_length=10)
```

*„MA“ getippt, X ausgewählt*
```
┌────────────────────┐
│NAME:MA_        2/10│
│ABCDEFGHIJKLMNOPQRST│
│UVWXYZÄÖÜß- ␣ ◄×    │
│<--              -->│
└────────────────────┘
    ▲  hell hinterlegt (Zeile 3)
```

*--> ausgewählt (fertig)*
```
┌────────────────────┐
│NAME:MAX_       3/10│
│ABCDEFGHIJKLMNOPQRST│
│UVWXYZÄÖÜß- ␣ ◄×    │
│<--              -->│
└────────────────────┘
                  ▲▲▲  hell hinterlegt (Zeile 4)
```

### Buchstabentastatur auf 16×2 (16×2)

```python
name = lcdlib.input_text("NAME")
```

*Nur eine Tastaturzeile sichtbar – sie scrollt mit*
```
┌────────────────┐
│NAME:_          │
│ABCDEFGHIJKLMNOP│
└────────────────┘
           ▲  hell hinterlegt (Zeile 2)
```

*Zweite Zeile mit Ä Ö Ü ß*
```
┌────────────────┐
│NAME:_          │
│QRSTUVWXYZÄÖÜß-␣│
└────────────────┘
             ▲  hell hinterlegt (Zeile 2)
```


---

## 5. Zahlentastatur

Eigenes Raster mit Ziffern und Löschen. Bereich wird geprüft.

### Alter eingeben (20×4)

```python
alter = lcdlib.input_number("ALTER", min_value=1, max_value=99)
```

*Rechts oben der erlaubte Bereich*
```
┌────────────────────┐
│ALTER:42_      1..99│
│0 1 2 3 4 5 6 7 8 9 │
│                  ◄×│
│<--              -->│
└────────────────────┘
     ▲  hell hinterlegt (Zeile 2)
```

### Zu großer Wert (20×4)

```python
alter = lcdlib.input_number("ALTER", min_value=1, max_value=99)
```

*Meldung statt Absturz*
```
┌────────────────────┐
│MAX 99              │
│0 1 2 3 4 5 6 7 8 9 │
│                  ◄×│
│<--              -->│
└────────────────────┘
                  ▲▲▲  hell hinterlegt (Zeile 4)
```

*Letzte Ziffer gelöscht*
```
┌────────────────────┐
│ALTER:12_      1..99│
│0 1 2 3 4 5 6 7 8 9 │
│                  ◄×│
│<--              -->│
└────────────────────┘
                   ▲▲  hell hinterlegt (Zeile 3)
```

### PIN (verdeckt) (20×4)

```python
pin = lcdlib.input_pin("PIN", length=4)
```

*Ziffern als **
```
┌────────────────────┐
│PIN:***_         3/4│
│0 1 2 3 4 5 6 7 8 9 │
│                  ◄×│
│<--              -->│
└────────────────────┘
       ▲  hell hinterlegt (Zeile 2)
```

### Zahlentastatur auf 16×2 (16×2)

```python
wert = lcdlib.input_number("WERT", min_value=-50, max_value=50)
```

*16×2: mit Vorzeichen-Taste*
```
┌────────────────┐
│WERT:7_         │
│0123456789  - ◄×│
└────────────────┘
        ▲  hell hinterlegt (Zeile 2)
```


---

## 6. Formulare

Mehrere Eingaben nacheinander. <-- geht einen Schritt zurück, --> zum nächsten.

### Anmeldung (20×4)

```python
form = lcdlib.Form(confirm=True)
form.add_text("NAME", max_length=8)
form.add_option("KLASSE", ["5A", "5B", "6A"])
form.add_yes_no("NEWSLETTER")
werte = form.run()
```

*Schritt 2: Auswahl*
```
┌────────────────────┐
│KLASSE              │
│  5A                │
│→ 5B                │
│  6A                │
└────────────────────┘
```

*Schritt 3: Ja/Nein*
```
┌────────────────────┐
│NEWSLETTER          │
│→ JA                │
│  NEIN              │
│                    │
└────────────────────┘
```

*Zusammenfassung – ↓ zeigt: es gibt mehr*
```
┌────────────────────┐
│SPEICHERN?          │
│NAME: EVA           │
│KLASSE: 5B         ↓│
│→JA        NEIN     │
└────────────────────┘
```

*Mit ↓ weiterblättern*
```
┌────────────────────┐
│SPEICHERN?          │
│KLASSE: 5B         ↑│
│NEWSLETTER: JA      │
│→JA        NEIN     │
└────────────────────┘
```

### Formular auf 16×2 (16×2)

```python
form = lcdlib.Form(confirm=True)
form.add_option("KLASSE", ["5A", "5B"])
form.add_yes_no("NEWSLETTER")
werte = form.run()
```

*Auswahl: ← / → zeigen die Richtung*
```
┌────────────────┐
│KLASSE          │
│←      5A      →│
└────────────────┘
```

*Zusammenfassung: oben blättert ↓ durch die Werte*
```
┌────────────────┐
│SPEICHERN?     ↓│
│→JA      NEIN   │
└────────────────┘
```

*1. Wert*
```
┌────────────────┐
│KLASSE: 5A     ↓│
│→JA      NEIN   │
└────────────────┘
```


---

## 7. Dialoge

Fertige Abfragen mit einer Zeile Code.

### Ja/Nein-Frage (20×4)

```python
if lcdlib.confirm("DATEI LÖSCHEN?"):
    lcdlib.message("GELÖSCHT")
```

*JA ist vorausgewählt*
```
┌────────────────────┐
│DATEI LÖSCHEN?      │
│→ JA                │
│  NEIN              │
│                    │
└────────────────────┘
```

### Meldung (20×4)

```python
lcdlib.message("GESPEICHERT", title="INFO", seconds=None)
```

*Wartet auf eine Taste*
```
┌────────────────────┐
│        INFO        │
│                    │
│    GESPEICHERT     │
│                    │
└────────────────────┘
```

### Warnung (20×4)

```python
lcdlib.alert("AKKU FAST LEER")
```

*Mit Titel*
```
┌────────────────────┐
│    ! WARNUNG !     │
│                    │
│   AKKU FAST LEER   │
│                    │
└────────────────────┘
```

### Schalter (20×4)

```python
licht = lcdlib.toggle("LICHT", False)
```

*← / → schaltet*
```
┌────────────────────┐
│LICHT               │
│                    │
│        [AN]        │
│                    │
└────────────────────┘
```

### Auswahl (20×4)

```python
farbe = lcdlib.selector("FARBE", ["ROT", "GRÜN", "BLAU"])
```

*↑ / ↓ wählt*
```
┌────────────────────┐
│FARBE               │
│                    │
│←       GRÜN       →│
│        2/3         │
└────────────────────┘
```

### Zähler (20×4)

```python
wert = lcdlib.counter("HELLIGKEIT", 50, 0, 100, step=5, unit="%")
```

*↑/↓ ±5, ←/→ ±50*
```
┌────────────────────┐
│HELLIGKEIT          │
│                    │
│      - 60% +       │
│      ←→ +-50       │
└────────────────────┘
```


---

## 8. Anzeigen

Fortschritt, Status und Werte – ohne zu warten.

### Fortschrittsbalken (20×4)

```python
lcdlib.progress(65, label="KOPIEREN")
```

*Ergebnis*
```
┌────────────────────┐
│                    │
│KOPIEREN            │
│██████████▎      65%│
│                    │
└────────────────────┘
```

### Status-Übersicht (20×4)

```python
lcdlib.status([("TEMP", "23.5°C"), ("FEUCHTE", "48%"), ("WLAN", "OK")], title="STATION")
```

*Ergebnis*
```
┌────────────────────┐
│      STATION       │
│TEMP          23.5°C│
│FEUCHTE          48%│
│WLAN              OK│
└────────────────────┘
```

### Uhr (20×4)

```python
lcdlib.clock(0, 0, seconds=True, date=True)
```

*Ergebnis*
```
┌────────────────────┐
│04.12.2026 20:27:14 │
│                    │
│                    │
│                    │
└────────────────────┘
```


---

## 9. Seiten

Eigene Bildschirme mit Live-Werten und eigenen Tasten.

### Live-Seite (20×4)

```python
messung = [21.5]

def zeichnen(lcd):
    lcdlib.print_at(0, 1, "TEMP: {:.1f}°C".format(messung[0]))
    lcdlib.print_at(0, 3, "OK = MESSEN")

def messen():
    messung[0] += 0.7

seite = lcdlib.Page("LIVE", draw=zeichnen, refresh_ms=1000)
seite.on("ok", messen)
lcdlib.open_page(seite)
```

*Nach einmal OK*
```
┌────────────────────┐
│        LIVE        │
│TEMP: 22.2°C        │
│                    │
│OK = MESSEN         │
└────────────────────┘
```


---

## 10. SD-Karte

Dateiauswahl und Textansicht direkt am LCD.

### Datei wählen (20×4)

```python
from lcdlib import sd
sd.init(folder="/tmp/skizze_sd")
sd.write("notiz.txt", "Hallo SD-Karte!\nZeile 2\nZeile 3")
sd.log("messung.csv", [("Temperatur", 22.5)])
sd.mkdir("archiv")
datei = sd.choose_file()
```

*Ordner zuerst, dann Dateien*
```
┌────────────────────┐
│    DATEI WÄHLEN    │
│→archiv/            │
│ messung.csv        │
│ notiz.txt          │
└────────────────────┘
```


---

## 11. WLAN

Fortschritt beim Verbinden wird automatisch angezeigt.

### Verbunden (20×4)

```python
import lcdlib.transfer as transfer
transfer.connect("MeinWLAN", "passwort")
```

*Ergebnis*
```
┌────────────────────┐
│WLAN OK             │
│192.168.178.77      │
│                    │
│                    │
└────────────────────┘
```


---

## 12. Umstieg von anderen Bibliotheken

Alter Code läuft weiter – Umlaute gehen jetzt auch.

### Arduino-Befehle (LiquidCrystal_I2C) (20×4)

```python
from lcdlib.compat import LiquidCrystal_I2C
lcd = LiquidCrystal_I2C(0x27, 20, 4)
lcd.init()
lcd.backlight()
lcd.setCursor(0, 0)
lcd.print("Arduino-Stil")
lcd.setCursor(0, 1)
lcd.print("Grüße!")
```

*Ergebnis*
```
┌────────────────────┐
│Arduino-Stil        │
│Grüße!              │
│                    │
│                    │
└────────────────────┘
```

