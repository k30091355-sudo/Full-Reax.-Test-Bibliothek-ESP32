# Zusatzwissen für den KI-Support – häufige Fragen und Fehler

Diese Datei ergänzt die Doku (BEFEHLE.md, ANLEITUNG.md, HARDWARE.md …) um
Erfahrungen aus der Praxis mit Thonny, ESP32 und einem 20x4-LCD.

## Grundgerüst eines Programms

```python
from machine import Pin
from time import sleep, ticks_ms, ticks_diff
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

def Start():
    lcdlib.message("Los geht's!", seconds=2)

def Hauptmenü():
    menu = lcdlib.Menu("HAUPTMENÜ")
    menu.add("Start", Start)
    menu.run()

lcdlib.run(Hauptmenü, globals())      # statt Hauptmenü() – erklärt Abstürze
```

`lcdlib.run(Hauptmenü, globals())` startet das Programm wie `Hauptmenü()`.
Stürzt es ab, steht in der Kommandozeile zusätzlich, in welcher Zeile der
Fehler ist, was er bedeutet und was man ändern muss (bei Tippfehlern mit
„Meintest du …?“). Alle Fehler mit Lösung: docs/FEHLER.md.

Auch ohne `lcdlib.run`: Stürzt eine Funktion ab, die ein Menü, eine Seite oder
eine Taste (`lcdlib.on_button`) gestartet hat, erklärt lcdlib den Fehler sofort
automatisch in der Kommandozeile. Für jeden anderen Fehler: die rote Meldung
kopieren und in der Kommandozeile eintippen:
`lcdlib.erklaere("NameError: name 'zeit' isn't defined")` – oder `lcdlib.warum()`
für den letzten Fehler. In eigenem try/except: `except Exception as e: lcdlib.erklaere(e)`.
Ausschalten der automatischen Erklärung: `lcdlib.fehlerhilfe(False)`.

Nur importieren, was man wirklich benutzt: `from lcdlib import sd` und
`from lcdlib import transfer` kosten RAM, auch wenn man sie nicht benutzt.

## Zurück zum Menü: return statt Hauptmenü() aufrufen

Eine Funktion, die aus einem Menü gestartet wurde, kehrt automatisch ins Menü
zurück, wenn sie zu Ende ist oder `return` erreicht. Niemals `Hauptmenü()`,
`An()` oder die eigene Funktion erneut aufrufen – sonst wird ein neues Menü
**im** alten geöffnet und der Speicher (Stapel) wächst bei jedem Durchgang.

Folgen: `RuntimeError: maximum recursion depth exceeded`,
`***ERROR*** A stack overflow in task mp_task has been detected` oder man muss
mehrmals auf „Hauptmenü“ drücken, bis man wirklich zurück ist.

Richtig:

```python
def Training():
    while True:
        Reax_Test()                      # kehrt nach dem Messen zurück
        if not lcdlib.confirm("Wiederholen?", yes="Ja", no="Hauptmenü"):
            return                       # zurück ins Menü
```

Wiederholen = `while`-Schleife, nicht die Funktion sich selbst aufrufen lassen.
`An()`/`Hauptmenü()` nur ein einziges Mal ganz unten im Programm aufrufen.

## Untermenüs direkt einhängen

Ein Untermenü, das nur weitere Punkte zeigt, direkt als Menü-Objekt angeben,
nicht über eine Funktion mit eigenem `menu.run()`. Das spart Stapelspeicher:

```python
def Statistiken():
    menu_platz = lcdlib.Menu("Platzierungen")
    menu_platz.add("Vom Durchschnitt", Anzeige1)
    menu = lcdlib.Menu("Statistiken")
    menu.add("Platzierungen", menu_platz)   # Menü-Objekt, keine Funktion
    menu.run()
```

## Menü ohne „Zurück“, Auswahl als Wert

```python
menu = lcdlib.Menu("Wähle deine Anzahl!", Zurück=False)
menu.add("3 Versuche", value=3)
menu.add("5 Versuche", value=5)
anzahl = menu.run()          # gibt 3 oder 5 zurück
```

Hat ein Menüpunkt kein Ziel, gibt `menu.run()` den `value` (oder den Namen)
zurück. Wird „Zurück“ gewählt, kommt `None` – das abfragen:
`if anzahl is None: return`.

## Häkchen hinter dem gewählten Menüpunkt

```python
HAKEN = "✓"
lcdlib.map_char(HAKEN, "check")          # einmal nach init()

menu.add("LED", value=1, status=lambda: HAKEN if Signal == 1 else "")
```

`status=` ist der Text rechts neben dem Menüpunkt. Das `lambda` sorgt dafür,
dass der aktuelle Wert beim Zeichnen genommen wird. Erscheint `?` statt des
Häkchens, fehlt `map_char` oder es wurde ein anderes Häkchen-Zeichen benutzt.

## global – wann man es braucht

`global name` braucht man nur, wenn eine Funktion einer Variablen von außen
einen **neuen Wert zuweist** (`=`). Zum Lesen braucht man es nicht.
Fehlermeldung ohne global: `NameError: local variable referenced before
assignment`.

## Variablen dauerhaft speichern (auch ohne Strom)

```python
import json
DATEI = "speicher.json"

def speichern(name, wert):
    try:
        with open(DATEI) as f:
            daten = json.load(f)
    except OSError:
        daten = {}
    daten[name] = wert
    with open(DATEI, "w") as f:
        json.dump(daten, f)

def laden(name, standard=0):
    try:
        with open(DATEI) as f:
            return json.load(f).get(name, standard)
    except OSError:
        return standard

Rekord = laden("Rekord")          # beim Start
speichern("Rekord", Rekord)       # nach jeder Änderung
```

Thonny-Falle: Ist `speicher.json` in einem Editor-Tab offen, zeigt der Tab
den alten Inhalt. Speichert man diesen Tab, wird die Datei überschrieben.
Tab schließen und die Datei neu öffnen.

Für viele Werte (z. B. alle Reaktionszeiten) gibt es `lcdlib.Liste("Name")`
mit `.add(wert)`, `.average()`, `.min()`, `.count()` – siehe BEFEHLE.md.

## Text in die Mitte, Variablen einbauen

```python
lcdlib.print_center(1, f"Zeit: {zeit} ms")         # Zeile 2 mittig (Zeilen 0–3)
lcdlib.info(f"Deine Zeit:\n{zeit} ms", center=True) # mit WEITER-Knopf
lcdlib.message("Gespeichert!", seconds=2)           # verschwindet von selbst
```

Eine Nachkommastelle: `round(wert, 1)` oder in f-Strings `{wert:.1f}`.
Ganzzahl-Division ohne Komma: `//`. Teilen durch 0 vorher abfangen.

## Ladebildschirm, Ladebalken, Ladeanimation

```python
lcdlib.loading("LADEN", 3)                 # Ladeanimation 3 Sekunden (wartet)

for i in range(101):                       # Ladebalken / Fortschrittsbalken
    lcdlib.progress(i, 100, "Hochfahren...")
    sleep(0.03)

l = lcdlib.Loading("Warte")                # Animation, Code läuft weiter
while RK.value() == 1:
    l.update()
    sleep(0.02)
l.done("Fertig!")
```

## Taster abfragen

```python
taste = lcdlib.wait_button()          # wartet: "up", "down", "left", "right", "ok"
taste = lcdlib.get_button()           # wartet nicht, sonst None

RK = Pin(14, Pin.IN, Pin.PULL_UP)     # eigener Taster: Pin -- Taster -- GND
if RK.value() == 0:                   # 0 = gedrückt, 1 = nicht gedrückt
    ...
```

In Python heißt es `and`, `or`, `not` (nicht `&&`, `||`, `!`).

Menüs reagieren standardmäßig beim Loslassen. Beim Drücken reagieren:
`lcdlib.step_on_release(False)`.

## Ton wie bei Arduino

```python
from lcdlib import tone, noTone
tone(4, 1000)          # Pin 4, 1000 Hz, läuft weiter
tone(4, 1000, 300)     # 300 ms, wartet
noTone(4)
```

Angenehm für einen Reaktionstest: ca. 800–1500 Hz.

## Fehler: LCD ERROR: Keine Antwort vom LCD an Adresse 0x27

Hardware, nicht Code: Wackelkontakt an SDA (21), SCL (22), VCC (5V/VIN) oder
GND, schlechtes USB-Kabel, Spannungseinbruch (z. B. Lautsprecher direkt am
Pin). Test: `lcdlib.scan_i2c()` muss 0x27 zeigen. Kurze Störungen überbrückt
`lcdlib.init(..., i2c_retries=5)`.
„Adresse 0x27 nicht gefunden. Keine I2C-Geräte am Bus“ heißt: Das LCD ist gar
nicht verbunden – Kabel einzeln prüfen, nicht über ausgeleierte
Breadboard-Kontakte.

## Taster zeigt immer 1

Der Taster ist nicht verbunden: ein Bein an den GPIO, das andere an GND.
Bei 4-beinigen Tastern zwei **diagonal gegenüberliegende** Beine benutzen.
Test: Pin mit einem Kabel direkt an GND halten – dann muss 0 kommen.

## MemoryError / WiFi Out of Memory

Der ESP32 (ohne PSRAM) hat für Python ca. 160 KB RAM. Freien Speicher
messen:

```python
import gc
gc.collect()
print("Frei:", gc.mem_free(), " Belegt:", gc.mem_alloc())
```

Sparen: unbenutzte Imports entfernen (`sd`, `transfer`), keine ineinander
gestapelten Funktionen (siehe oben), `gc.collect()` vor großen Aktionen.
WLAN braucht viel RAM; „WiFi Out of Memory“: WLAN gleich am Programmanfang
aktivieren und den ESP32 mit der EN-Taste neu starten.

## Thonny-Tipps

- STOP startet den ESP32 neu (soft reboot) – danach sind alle Funktionen weg.
- Strg+C hält das Programm an und zeigt, in welcher Zeile es gerade war
  (`KeyboardInterrupt` ist dann kein Fehler).
- „Device is busy“: Das Programm läuft noch – erst STOP drücken.
- `>>>` in der Shell heißt: Das Programm ist zu Ende (oder abgestürzt).
  Dann reagieren auch die Taster nicht mehr.
- Einrückung immer 4 Leerzeichen; Fehler `IndentationError`.
- `SyntaxError: can't assign to expression`: In Variablennamen kein `-`,
  sondern `_` benutzen (`Platz1_1`, nicht `Platz1-1`). Links vom `=` steht
  immer die Variable, rechts die Rechnung.

## Text von unten nach oben durchlaufen lassen (Abspann)

```python
lcdlib.credits([
    "Reax-Test",
    "",
    "Danke fürs",
    "Mitmachen!",
], speed=0.7)
```

`speed` = Sekunden pro Zeile (kleiner = schneller). Eine Taste bricht ab.
`loops=2` lässt ihn zweimal laufen, `center=False` schreibt linksbündig.
Das LCD verschiebt ganze Zeilen, der Text springt also Zeile für Zeile.


## Frühstart erkennen (Taste zu früh gedrückt)

`sleep()` schläft komplett – währenddessen wird keine Taste gelesen. Deshalb
in kleinen Schritten warten und dabei die Taste prüfen. Gedrückt = 0 (PULL_UP).

```python
def Frühstart(wartezeit):
    while RK.value()==0:                # erst loslassen
        sleep(0.01)
    start = ticks_ms()
    while ticks_diff(ticks_ms(), start) < wartezeit:
        if RK.value()==0:
            return True                 # Frühstart
        sleep(0.01)
    return False                        # alles ok
```

Aufruf in einer Schleife, damit der Versuch bei Frühstart neu beginnt:

```python
    while True:
        lcdlib.print_center(1,"Warte...")
        if Frühstart(randint(2000,5000)):
            lcdlib.message("Zu früh!", seconds=2)
            continue                    # Versuch von vorne
        break
```

## return True / return False – was heißt das?

`return` beendet die Funktion sofort und gibt einen Wert zurück. `True` = ja,
`False` = nein. `if meine_funktion():` läuft, wenn `True` zurückkommt.
`lcdlib.confirm(...)` funktioniert genauso. Was hinter `return` steht, wird
nie ausgeführt.

## Fehler: TypeError: function takes 1 positional arguments but 0 were given

Die Funktion erwartet einen Wert in den Klammern (`def f(zeit):`), wird aber
ohne aufgerufen (`f()`). Lösung: beim Aufruf mitgeben, z. B. `f(Zeit)`. Oft
steht noch eine alte Aufrufzeile im Programm – mit Strg+F suchen.

## Fehler: SyntaxError: 'break'/'continue' outside loop

`break` und `continue` gehen nur innerhalb von `while` oder `for`. Meist fehlt
die Zeile `while True:` oder die Zeilen darunter sind nicht weiter eingerückt.
In Thonny: Zeilen markieren und Tab drücken rückt alle 4 Leerzeichen ein.

## Variable ist in der anderen Funktion 0 oder falsch (lokal vs. global)

Wird einer Variablen in einer Funktion ein Wert zugewiesen (`Zeit=randint(...)`),
gilt sie nur dort. Eine andere Funktion sieht die globale Variable mit dem
alten Wert. Lösung: als Parameter übergeben (`f(Zeit)` / `def f(Zeit):`)
oder in beiden Funktionen `global Zeit` schreiben.

## Taster abfragen: value() mit Klammern

`RK.value()` liest den Taster. `RK.value` ohne Klammern ist die Funktion
selbst – `RK.value==0` ist dann immer falsch, es passiert nichts.

## Welcher Pin für eine LED?

Gut: GPIO 16, 17 oder 15. LED immer mit Vorwiderstand 220–330 Ω:
GPIO → Widerstand → LED + (langes Bein), LED − → GND.
Nicht nehmen: 21/22 (I²C), Tasten-Pins, 34–39 (nur Eingang), 6–11 (Flash),
0, 2, 12 (Boot-Pins).

```python
LED = Pin(16, Pin.OUT)
LED.on()
LED.off()
```

## Uhrzeitmodul anschließen (DS3231, auch „für Pi“ mit + D C NC −)

+ → 3V3, D (SDA) → GPIO 21, C (SCL) → GPIO 22, NC frei lassen, − → GND.
D und C dürfen an dieselben Pins wie SDA/SCL vom LCD (I²C-Bus).
Test: `I2C(0, sda=Pin(21), scl=Pin(22)).scan()` zeigt 0x68 (Uhr) und 0x27 (LCD).

## Lautsprecher / Buzzer anschließen – welchen Code brauche ich?

lcdlib KANN Ton: `from lcdlib import tone, noTone` (ganz einfach, wie
Arduino), `from lcdlib import piezo` (Piezo, Ton kommt ohne Verzögerung)
oder `from lcdlib import sound` (Melodien, Lautstärke, WAV).
Ein LCD ist dafür nicht nötig.

Anschluss: Passiver Piezo-Summer (Buzzer): + an GPIO 4, − an GND (darf
direkt). Normaler Lautsprecher (4–8 Ω) NIE direkt an einen Pin, sondern über
PAM8403-Modul/Transistor (GPIO 4) oder I2S-Verstärker MAX98357A
(BCLK 14, LRC 13, DIN 4). Details: docs/HARDWARE.md → Ton.

Ganz einfach:
```python
from lcdlib import tone, noTone

LAUTSPRECHER = 4               # Pin, an dem Buzzer/Verstärker hängt
tone(LAUTSPRECHER, 1000, 200)  # 1000 Hz für 200 ms
tone(LAUTSPRECHER, 440)        # Dauerton ...
noTone(LAUTSPRECHER)           # ... wieder aus
```

Fertige Mini-Programme (ohne LCD, nur tone/noTone): examples/einfach/ton/
1_piep, 2_an_und_aus, 3_tief_und_hoch, 4_tonleiter, 5_sirene, 6_melodie
(Alle meine Entchen), 7_klingel (Taster an Pin 27 → Ton).

Mit Melodien und Lautstärke:
```python
from lcdlib import sound

sound.init(pin=4, volume=7)    # Buzzer oder PAM8403/Transistor
# sound.init(bclk=14, lrc=13, din=4)   # stattdessen: MAX98357A (auch WAV)
sound.beep()                   # kurzer Piep
sound.play("C4 E4 G4 C5:2", wait=True)  # Melodie
sound.effect("fertig")         # eingebauter Ton, Namen: sound.effects()
sound.volume(5)                # 0 bis 10
```

## Piezo ohne Verzögerung (Reaktionstest, Startsignal) – piezo

Wenn der Ton SOFORT kommen muss (z. B. beim Reaktionstest das Signal
„jetzt!“), `from lcdlib import piezo` nehmen. Ein Lautsprecher mit
Verstärker (I2S/MAX98357A) puffert den Ton vorher, dadurch kommt er etwas zu
spät. Der Piezo hängt direkt am Pin: piezo.an() schaltet ohne Warten.
Kein init, kein LCD nötig. Piezo + an GPIO 4, − an GND.

```python
from lcdlib import piezo

PIEZO = 4
piezo.bereit(PIEZO)          # optional: vorbereiten, dann ist schon der 1. Ton sofort da
piezo.an(PIEZO)              # Ton an (2000 Hz) – kehrt sofort zurück
piezo.aus(PIEZO)             # Ton aus
piezo.piep(PIEZO)            # kurzer Piep (100 ms, wartet)
piezo.ton(PIEZO, 440, 500)   # 440 Hz, 500 ms (wartet)
piezo.an(PIEZO, 1000)        # Dauerton mit 1000 Hz
piezo.alarm(PIEZO, mal=3)    # dreimal schnell piepen
piezo.melodie(PIEZO, "C4 E4 G4 C5:2")
piezo.lautstaerke(5)         # 0 bis 10
piezo.aktiv(PIEZO)           # nur bei AKTIVEM Summer (piept von selbst)
```

Im Reaktionstest: `startzeit = ticks_ms()` und direkt danach `piezo.an(T)`,
beim Drücken `piezo.aus(T)`. Bei einem Frühstart auch `piezo.aus(T)`.
Englische Namen gehen auch: piezo.on, piezo.off, piezo.beep, piezo.tone.

## Ton ohne LCD

Für Ton ist kein LCD nötig – `lcdlib.init(...)` einfach weglassen:

```python
from lcdlib import tone, noTone
tone(4, 440, 300)       # 440 Hz, 300 ms
```

Soll ein Programm mit UND ohne angeschlossenes LCD laufen:
`lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22, required=False)`.
Fehlt das LCD, läuft es ohne Anzeige weiter.

## Herz ♥ oder andere Symbole im Text

Einmal oben: `lcdlib.map_char("♥","heart")`, danach geht ♥ in jedem Text.
Eingebaute Symbole: heart, bell, lock, check, wifi, thermo, deg, up, down.
Erscheint „?“, wurde ein anderes, ähnlich aussehendes Zeichen benutzt – das
Zeichen aus map_char kopieren.

## OLED: Text und Emojis (ein oder zwei OLEDs)

`from lcdlib import oled` – danach geht es OHNE init los (sucht selbst):
`oled.print("Hallo")`, `oled.print_line(0, "Punkte: 7", align="center")`,
`oled.emoji("glücklich")` (groß in der Mitte – bei zwei OLEDs halb links,
halb rechts), `oled.scroll_text("Super {herz}")`, `oled.clear()`.
Alle Emoji-Namen zeigt `oled.emojis()`. Anleitung: docs/OLED.md,
Beispiele 22–25 (examples/einfach/22_oled_text.py usw.).
OLEDs sind nur zum Anzeigen da: KEINE Menüs, keine message(), keine
Tastaturen – die bleiben auf dem LCD (`lcdlib.Menu` usw.).
Unterstützt: SSD1306 (meist 0,96") und SH1106 (meist 1,3"), 128x64 oder 128x32.

## OLED anschließen und zwei OLEDs nebeneinander

Pins: VCC an 3.3V, GND, SDA an 21, SCL an 22 – dieselben Pins wie das LCD
sind ok (I²C-Bus teilen). Adresse meist 0x3C, manchmal 0x3D.
Zwei OLEDs am SELBEN Bus brauchen verschiedene Adressen: auf der Rückseite
eines OLEDs den Widerstand bei „0x78/0x7A“ umlöten (dann 0x3D). Ohne Löten:
das zweite OLED an eigene Pins hängen und `oled.init(sda2=18, scl2=19)`.
Zwei OLEDs sind EINE breite Fläche: 256 x 64 Punkte (x 0–127 links,
128–255 rechts). Falsch herum? `oled.init(swap=True)`. Auf dem Kopf?
`oled.init(flip=True)`. Rand zwischen den Gläsern ausgleichen: `gap=6`.
Nur eins benutzen: `oled.init(count=1)`. `oled.info()` zeigt in Thonny,
was gefunden wurde.

## OLED Text: print, print_line, print_at

`oled.print("Hallo", 42)` schreibt Zeile für Zeile (wie print in Thonny),
bei voller Anzeige rutscht alles nach oben; langer Text wird umgebrochen.
`oled.print_line(zeile, "Text", align="left"/"center"/"right", size=1)`:
Zeilen 0–7 bei size=1 (8 Punkte hoch), 0–3 bei size=2. Die Zeile wird
vorher gelöscht – gut für Werte, die sich ändern (Punkte, Zeit).
`oled.print_at(x, y, "Text", size=2)` an einen Punkt; x=None = mittig.
`display=1` (linkes OLED) / `display=2` (rechtes OLED) beschränkt auf ein
OLED, ohne display gilt die ganze Fläche. `invert=True` = hell auf dunkel
umgekehrt. Text messen: `oled.text_width("Hi", size=2)`.
Umlaute, °, €, ♥, ★, ✓, ✗, ♪ und Pfeile gehen direkt im Text.

## OLED Emojis: Namen und Größe

Smileys: glücklich, lachen, grinsen, mittel, unsicher, traurig, weinen,
zwinkern, verliebt, cool, überrascht, wütend, zunge, schlafen, kuss, tot,
genervt, lachtränen.
Symbole: herz, herz_leer, herz_gebrochen, stern, sonne, mond, wolke, blitz,
regen, haken, kreuz, achtung, note, pokal, krone, stoppuhr, daumen_hoch,
daumen_runter, pfeil_rechts, pfeil_links, pfeil_hoch, pfeil_runter.
Andere Wörter gehen auch: gut→glücklich, schlecht→traurig, neutral→mittel,
sauer→wütend, ok→haken, sieger→pokal, müde→schlafen, like→daumen_hoch.
ae/oe/ue statt ä/ö/ü geht (gluecklich). Unbekannter Name → OLED-FEHLER mit
Vorschlägen.
`oled.emoji("herz")` = so hoch wie das OLED, genau in der Mitte (bei zwei
OLEDs über die Mitte). `size=` 8 bis 128 Punkte, `x=`, `y=` = linke obere
Ecke, `display=1`/`2` = Mitte eines OLEDs. Alle nacheinander zeigen:
`oled.emoji_demo()`.

## OLED Emoji im Text und .format()

Im Text wird `{name}` zum kleinen Emoji: `oled.print("Gut {glücklich}")`,
`oled.scroll_text("Sieg {pokal}")`. ACHTUNG mit `.format()`: dort sind
geschweifte Klammern Platzhalter, `"{pokal} {} ms".format(zeit)` gibt
KeyError: 'pokal'. Richtig: Klammern doppelt schreiben,
`"{{pokal}} {} ms".format(zeit)`, oder f-String `f"{{pokal}} {zeit} ms"`,
oder ohne format: `"{pokal} " + str(zeit) + " ms"`.

## OLED Lauftext über zwei OLEDs

`oled.scroll_text("Hallo Welt {herz}")` läuft von rechts nach links, bei
zwei OLEDs nahtlos vom rechten aufs linke. Optionen: `size=` (Standard 2),
`loops=` (Durchläufe), `speed_ms=` (Pause je Schritt, kleiner = schneller),
`step=` (Punkte je Schritt, größer = schneller), `y=` (Höhe, sonst mittig),
`display=1`/`2` nur auf einem OLED. Der Befehl wartet, bis der Text durch
ist. Anderer Name: `oled.lauftext(...)`. Feste Überschrift + Lauftext:
erst `oled.print_line(0, "News")`, dann `oled.scroll_text("...", y=24)`.

## OLED Animation: Smiley weint, kneift die Augen, blinzelt, zwinkert

Fertige Animationen mit EINEM Befehl (wartet, bis sie fertig ist):
```python
from lcdlib import oled
oled.animation("weinen")            # Tränen laufen über die Wangen
oled.animation("kneifen")           # Augen zusammenkneifen  >  <
oled.animation("blinzeln", mal=3)   # dreimal blinzeln
oled.animation("zwinkern")
oled.animation("lachen")            # lacht und hüpft
oled.animation("herz")              # Herzschlag
oled.animation("schlafen")          # Zzz
oled.animation("verliebt")          # Herzaugen pochen
oled.animation("wütend")            # schüttelt sich
oled.animation("überrascht")        # springt hoch
oled.animation("staunen")           # Mund geht auf
oled.animation("nicken")            # ja
oled.animation("kopfschütteln")     # nein
oled.animationen()                  # alle Namen in Thonny anzeigen
```
Optionen: mal=3 (wie oft), size=48 (Größe), display=1 oder 2 (nur linkes/
rechtes OLED), tempo=200 (doppelt so schnell). "kneifen" gibt es auch als
normales Emoji: oled.emoji("kneifen").

## OLED bewegen: Emoji laufen lassen, hüpfen, wackeln, Text nach oben

```python
oled.emoji_lauf("herz")                       # läuft über BEIDE OLEDs
oled.emoji_lauf("pokal", richtung="hoch")     # "rechts", "links", "hoch", "runter"
oled.huepfen("glücklich", mal=3)
oled.wackeln("wütend")
oled.scroll_text("Danke {herz}", richtung="hoch")   # Lauftext nach oben
oled.hin_und_her("Bereit?")                   # Text prallt hin und her
oled.blinken(mal=3)                           # ganzes Bild blinkt
```
Selbst gemacht geht auch: zwei Emojis abwechseln, z. B. oled.emoji("glücklich"),
sleep(0.6), oled.emoji("zwinkern"), sleep(0.3).

## OLED zusammen mit LCD-Menü

Das Menü läuft auf dem LCD, die OLEDs zeigen dazu ein Gesicht/Ergebnis:
in den Menü-Funktionen einfach `oled.emoji(...)`/`oled.print_line(...)`
aufrufen. LCD und OLEDs dürfen an denselben Pins hängen; das LCD hat eine
andere Adresse (0x27/0x3F), die OLEDs 0x3C/0x3D. Fertiges Beispiel:
examples/schwer/25_oled_stimmung.py (Reaktionstest mit Gesicht).

## OLED zeichnen: Punkte, Linien, Rechtecke, Kreise

`oled.pixel(x, y)`, `oled.line(x0, y0, x1, y1)`, `oled.rect(x, y, b, h,
fill=True)`, `oled.circle(x, y, r, fill=False)`; `color=0` löscht.
Viele Teile ohne Flackern: `oled.auto_show(False)`, alles zeichnen, dann
`oled.show()`. Helligkeit `oled.contrast(0–255)`, `oled.invert()`,
`oled.off()`/`oled.on()`. Größe: `oled.width()` (128 oder 256),
`oled.height()`, `oled.count()`.

## OLED Probleme lösen

- „Kein OLED gefunden“: VCC 3.3V, GND, SDA/SCL vertauscht? `oled.info()`.
- Streifen/Pixelmüll am Rand, Bild verschoben → 1,3"-OLED: `oled.init(chip="SH1106")`.
- Bild nur halb/doppelt, OLED ist 128x32 → `oled.init(height=32)`.
- Nur ein OLED geht: beide haben dieselbe Adresse → eins umlöten (0x3D)
  oder `sda2=`/`scl2=` benutzen.
- Links/rechts vertauscht → `swap=True`; auf dem Kopf → `flip=True`.
- KeyError bei Emoji in `.format()` → `{{name}}` (siehe oben).
- „display=2 gibt es nicht“ → nur ein OLED angeschlossen, display weglassen.
- Nichts zu sehen nach `oled.auto_show(False)` → `oled.show()` vergessen.

## Platzierung zeigt „Platzhalter“

Die Variable wurde in diesem Fall nie gesetzt und hat noch den Startwert.
Meist ist der Name vertippt (z. B. `Plazierung` statt `Plazierung1`) – alle
Zweige von if/elif/else prüfen.
