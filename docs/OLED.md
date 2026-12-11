# OLED – Text, Emojis und Lauftext (auch auf zwei OLEDs)

`from lcdlib import oled` steuert ein oder **zwei** kleine OLEDs
(128 × 64 Punkte, SSD1306 oder SH1106). Die OLEDs sind nur zum **Anzeigen**
da, also für Text, Emojis und Lauftext. Menüs und Tastaturen bleiben auf dem LCD.

![Zwei OLEDs nebeneinander, ein Smiley genau über der Mitte](bilder/oled_mitte.svg)

Zwei OLEDs nebeneinander sind **eine breite Fläche** von 256 × 64 Punkten.
Ein Emoji ohne Position steht genau in der Mitte: Die linke Hälfte liegt am
rechten Rand des linken OLEDs, die rechte Hälfte am linken Rand des rechten.

> Getestet ist das Modul mit einem Emulator (genau nach dem Datenblatt),
> nicht an echten OLEDs. Wenn etwas anders aussieht als hier beschrieben,
> hilft meistens ein Punkt aus [Fehlersuche](#fehlersuche).

---

## Schnellstart

```python
from lcdlib import oled

oled.print("Hallo!")              # Text, Zeile für Zeile
oled.emoji("glücklich")           # Smiley groß in der Mitte
oled.scroll_text("Super {herz}")  # Lauftext, {herz} = Emoji im Text
```

Ein `oled.init()` ist **nicht nötig**: Beim ersten Befehl werden die OLEDs
automatisch gesucht. Ein LCD braucht man dafür nicht.

Ausprobieren ohne ESP32 (am PC, im Hauptordner):

```
python tools/simulator.py examples/einfach/23_oled_emojis.py
```

Der Simulator zeigt die beiden OLEDs unter dem LCD an. Mit `--png bild.png`
speichert er am Ende ein Bild davon.

---

## Verkabelung

Benutzt werden die OLEDs mit **4 Pins** (I²C): GND, VCC, SCL, SDA.

| OLED | ESP32 |
|---|---|
| GND | GND |
| VCC | **3V3** (die meisten gehen auch an 5 V, 3,3 V ist sicherer) |
| SCL | GPIO 22 |
| SDA | GPIO 21 |

- Das OLED darf an **dieselben Pins wie das LCD**. Jedes Gerät hat seine
  eigene Adresse: LCD meist `0x27`, OLED `0x3C`.
- Module mit **7 Pins** (SPI, beschriftet mit D0, D1, RES, DC, CS) gehen
  hiermit **nicht**.
- Adresse unbekannt? `lcdlib.scan_i2c()` zeigt alle Geräte. OLEDs heißen
  dort „OLED-Display“.

### Zwei OLEDs nebeneinander

Beide OLEDs haben ab Werk meist dieselbe Adresse (`0x3C`). Es gibt zwei
Möglichkeiten:

**A) Adresse umlöten (beide an SDA 21 / SCL 22):** Auf der Rückseite eines
OLEDs steht „IIC ADDRESS SELECT 0x78 / 0x7A“. Den kleinen Widerstand von
**0x78 auf 0x7A** umlöten. Dann hat dieses OLED die Adresse `0x3D`
(0x78 und 0x7A sind dieselben Adressen, nur anders geschrieben).
Das OLED mit `0x3C` ist dann **links**, das mit `0x3D` **rechts**.

**B) Zweites OLED an eigene Pins (ohne Löten):**

| Zweites OLED | ESP32 |
|---|---|
| GND / VCC | GND / 3V3 |
| SCL | z. B. GPIO 19 |
| SDA | z. B. GPIO 18 |

```python
oled.init(sda2=18, scl2=19)       # einmal am Anfang
```

Danach gehen alle Befehle wie gewohnt.

- **Links und rechts vertauscht?** `oled.init(swap=True)`
- **Bild steht auf dem Kopf?** `oled.init(flip=True)`
- **Lücke zwischen den Gläsern:** Zwischen den beiden OLEDs ist ein Rand.
  Mit `oled.init(gap=6)` werden 6 unsichtbare Punkte eingeplant, dann wirken
  Emojis über der Mitte nicht gestaucht. Die Fläche wird dadurch 262 Punkte
  breit; das rechte OLED beginnt bei x = 134.
- `oled.info()` zeigt in Thonny, welche OLEDs gefunden wurden.

---

## Die Fläche: x und y in Punkten

```
 x = 0                     127 128                    255
   ┌─────────────────────────┐┌─────────────────────────┐ y = 0
   │      linkes OLED        ││      rechtes OLED       │
   │                         ││                         │
   └─────────────────────────┘└─────────────────────────┘ y = 63
```

Mit **einem** OLED geht x nur von 0 bis 127. Text-Zeilen sind 8 Punkte
hoch: Zeile 0 beginnt bei y = 0, Zeile 1 bei y = 8, und so weiter bis Zeile 7.

---

## Befehle

**Die einfachen Befehle:** Mehr braucht man meistens nicht.

| Befehl | Aufgabe | Beispiel |
|---|---|---|
| `oled.print(text)` | Text ausgeben wie in Thonny; ist es voll, rutscht alles nach oben | `oled.print("Hallo")` |
| `oled.print_line(zeile, text)` | Eine Zeile neu schreiben (Rest der Zeile wird gelöscht) | `oled.print_line(0, "Punkte: 7")` |
| `oled.emoji(name)` | Emoji groß in der Mitte | `oled.emoji("herz")` |
| `oled.scroll_text(text)` | Lauftext von rechts nach links (über beide OLEDs) | `oled.scroll_text("Gewonnen {pokal}")` |
| `oled.animation(name)` | Smiley-Animation, z. B. weinen oder Augen kneifen | `oled.animation("weinen")` |
| `oled.emoji_lauf(name)` | Emoji läuft über beide OLEDs | `oled.emoji_lauf("herz")` |
| `oled.clear()` | Alles löschen | `oled.clear()` |
| `oled.emojis()` | Alle Emoji-Namen in Thonny anzeigen | `oled.emojis()` |

**Mehr Möglichkeiten** (alle Angaben darf man weglassen):

| Befehl | Aufgabe |
|---|---|
| `oled.print(text, size=2)` | doppelt so groß (size 1 bis 8) |
| `oled.print_line(zeile, text, align="center", size=1, display=None, invert=False)` | `align`: `"left"`, `"center"`, `"right"`; `display=1` nur linkes, `display=2` nur rechtes OLED; `invert=True`: dunkle Schrift auf hellem Balken |
| `oled.print_at(x, y, text, size=1, display=None, invert=False)` | Text an eine genaue Stelle (in Punkten); `x=None`: waagrecht in die Mitte, `y=None`: senkrecht in die Mitte |
| `oled.emoji(name, x=None, y=None, size=None, display=None, invert=False)` | `size`: Größe in Punkten (8 bis 128; weglassen = 64); `x`, `y`: linke obere Ecke; `display=1`/`2`: Mitte des linken/rechten OLEDs |
| `oled.scroll_text(text, y=None, size=2, loops=1, speed_ms=20, step=2, display=None, invert=False, richtung="links")` | `y`: obere Kante (weglassen = Mitte); `loops`: wie oft; `step`: Punkte pro Schritt (größer = schneller); `richtung`: `"links"`, `"rechts"`, `"hoch"` (wie ein Abspann), `"runter"`; auch `oled.lauftext(...)` |
| `oled.animation(name, mal=1, size=None, display=None, tempo=100)` | fertige Animation; `mal`: wie oft; `tempo=200` doppelt so schnell; Namen: `oled.animationen()` |
| `oled.emoji_lauf(name, richtung="rechts", size=None, y=None, loops=1, step=2)` | Emoji läuft durchs Bild (`"rechts"`, `"links"`, `"hoch"`, `"runter"`) |
| `oled.huepfen(name, mal=3, size=None, hoehe=None)` | Emoji hüpft |
| `oled.wackeln(name, mal=3, size=None)` | Emoji wackelt hin und her |
| `oled.hin_und_her(text, mal=2, size=2)` | Text wandert hin und her und prallt an den Rändern ab |
| `oled.blinken(mal=3, ms=300)` | das ganze Bild blinkt |
| `oled.clear(display=1)` | nur das linke (oder `2`: rechte) OLED löschen |
| `oled.emoji_demo(pause_ms=1500)` | alle Emojis nacheinander mit Namen zeigen, zum Aussuchen |
| `oled.text_width(text, size=1)` | wie breit ein Text ist (in Punkten) |
| `oled.init(...)` | selbst starten, siehe [Zwei OLEDs](#zwei-oleds-nebeneinander) und [alle Angaben](#oledinit--alle-angaben) |
| `oled.info()` / `oled.count()` / `oled.width()` / `oled.height()` | gefundene OLEDs / Anzahl / 128 oder 256 / 64 |
| `oled.contrast(0 … 255)` | Helligkeit |
| `oled.invert()` / `oled.invert(False)` | alles umdrehen (hell ↔ dunkel) / wieder normal |
| `oled.off()` / `oled.on()` | ausschalten (Bild bleibt gespeichert) / wieder an |
| `oled.flip()` | Bild um 180° drehen |
| `oled.pixel(x, y)` / `oled.get_pixel(x, y)` | Punkt setzen / lesen |
| `oled.line(x0, y0, x1, y1)` | Linie |
| `oled.rect(x, y, w, h, fill=False)` | Rechteck; `fill=True, color=0` löscht einen Bereich |
| `oled.circle(x, y, r, fill=False)` | Kreis |
| `oled.auto_show(False)` + `oled.show()` | erst alles zeichnen, dann auf einmal zeigen (flackert nicht) |

### Text

- **Umlaute** ä ö ü Ä Ö Ü ß gehen direkt, dazu die Zeichen
  `° € µ ² ³ · ♥ ♡ ☺ ☹ ★ ☆ ✓ ✗ ♪ → ← ↑ ↓ █ ☀`.
- Mit `size=1` passen **21 Zeichen** auf ein OLED, mit zwei OLEDs 42.
  Bei `oled.print` werden zu lange Zeilen an Leerzeichen umgebrochen.
- Zahlen ändern sich? Mit `print_line` wird die Zeile jedes Mal sauber neu
  geschrieben:

```python
for i in range(100):
    oled.print_line(3, "Zeit: {} ms".format(i), align="center")
```

### Emojis

![Alle Emojis mit Namen](bilder/oled_emojis.svg)

- Name in Anführungszeichen: `oled.emoji("zwinkern")`. Groß- und
  Kleinschreibung ist egal, `ue` statt `ü` geht auch (`"ueberrascht"`).
- Es gibt auch andere Namen: `"gut"` = glücklich, `"schlecht"` = traurig,
  `"neutral"` = mittel, `"sauer"` = wütend, `"ok"` = haken, `"sieger"` = pokal …
- **Jede Größe:** `size=16`, `32`, `48`, `64` (ganz hoch) … Gesichter
  sehen ab 24 Punkten am besten aus.
- **Im Text:** `{name}` wird zum kleinen Emoji in Texthöhe:
  `oled.print("Ich {herz} dich")`, `oled.scroll_text("Top {daumen_hoch}", size=3)`.
- **Achtung bei `.format()`:** Dort haben `{ }` schon eine Bedeutung. Für ein
  Emoji darum **doppelte** Klammern schreiben:

```python
oled.scroll_text("Bestzeit {{pokal}} {} ms".format(zeit))     # richtig
```

```
oled.scroll_text("Bestzeit {pokal} {} ms".format(zeit))       # FALSCH: KeyError: 'pokal'
```

Der Code-Prüfer im KI-Support findet diesen Fehler auch.

- **Zwinkern als Bewegung:** dafür gibt es fertige Animationen (siehe
  unten): `oled.animation("zwinkern")`. Selbst gemacht geht es auch, indem
  man zwei Emojis schnell abwechselt:

```python
from time import sleep
while True:
    oled.emoji("glücklich")
    sleep(2)
    oled.emoji("zwinkern")
    sleep(0.3)
```

Ein neues Emoji überschreibt das alte an derselben Stelle ganz. Gesendet
wird nur, was sich geändert hat; deshalb flackert nichts.

### Lauftext

```python
oled.scroll_text("Hallo {glücklich}")                  # Mitte, size=2
oled.scroll_text("GEWONNEN", size=4, step=4, loops=2)  # groß und schnell
oled.print_line(0, "Nachricht:")
oled.scroll_text("Bestzeit 231 ms", y=24, size=3)      # unter einer festen Zeile
```

Bei zwei OLEDs läuft der Text **nahtlos** vom rechten aufs linke OLED.
`scroll_text` wartet, bis der Text durchgelaufen ist. Eine Melodie von
`lcdlib.sound` spielt dabei weiter.

### Animationen – Smileys, die sich bewegen

```python
oled.animation("weinen")              # Tränen laufen herunter
oled.animation("kneifen")             # Augen zusammenkneifen  >  <
oled.animation("blinzeln", mal=3)     # dreimal blinzeln
oled.animation("herz", display=2)     # Herzschlag nur auf dem rechten OLED
oled.animationen()                    # alle Namen in Thonny anzeigen
```

![Alle Animationen Bild für Bild](bilder/oled_animationen.svg)

| Name | Was passiert |
|---|---|
| `blinzeln` | Augen gehen kurz zu und wieder auf |
| `zwinkern` | ein Auge zwinkert |
| `kneifen` | Augen werden zusammengekniffen (> <), breites Lachen |
| `weinen` | Tränen laufen über beide Wangen |
| `lachen` | lacht und hüpft dabei |
| `schlafen` | Zzz steigen auf |
| `verliebt` | Herzaugen pochen |
| `herz` | Herzschlag |
| `wütend` | schüttelt sich vor Wut |
| `überrascht` | springt vor Schreck hoch |
| `staunen` | Mund geht auf |
| `nicken` / `kopfschütteln` | ja / nein |

Andere Namen gehen auch: `"augen kneifen"`, `"heulen"`, `"herzschlag"`,
`"ja"`, `"nein"` … Die Animation **wartet**, bis sie fertig ist, und lässt das
letzte Bild stehen. Text, der daneben steht, bleibt erhalten.

### Bewegen: Emojis und Text laufen lassen

```python
oled.emoji_lauf("herz")                         # von links nach rechts über BEIDE OLEDs
oled.emoji_lauf("pokal", richtung="hoch", size=32)
oled.huepfen("glücklich", mal=3)                # hüpft
oled.wackeln("wütend")                          # wackelt
oled.scroll_text("Danke {herz}", richtung="hoch")  # Text läuft nach oben
oled.hin_und_her("Bereit?")                     # Text prallt hin und her
oled.blinken()                                  # alles blinkt dreimal
```

Bei zwei OLEDs läuft alles **nahtlos** über beide hinweg.

---

## `oled.init()` – alle Angaben

| Angabe | Bedeutung | Standard |
|---|---|---|
| `sda`, `scl` | Pins des (ersten) OLEDs | wie das LCD, sonst 21 / 22 |
| `address` | `0x3C` oder `0x3D` | automatisch |
| `sda2`, `scl2`, `address2` | zweites OLED an eigenen Pins / mit fester Adresse | – |
| `count` | `1`: nur ein OLED benutzen, `2`: zwei verlangen (Fehlermeldung, wenn eins fehlt) | so viele, wie gefunden werden |
| `chip` | `"SSD1306"` (meist 0,96") oder `"SH1106"` (meist 1,3") | `"SSD1306"` |
| `height` | `64` oder `32` (kleine 128×32-OLEDs) | `64` |
| `gap` | Lücke zwischen den OLEDs in Punkten | `0` |
| `swap` | links und rechts tauschen | `False` |
| `flip` | Bild um 180° drehen | `False` |
| `freq` | I²C-Takt für eigene Pins | `400000` |

---

## Fehlersuche

| Was passiert | Lösung |
|---|---|
| `OLED-FEHLER: Kein OLED gefunden` | VCC an 3V3, GND, SDA, SCL prüfen; `lcdlib.scan_i2c()` zeigt, was gefunden wird |
| Nur ein OLED geht, das andere bleibt schwarz | Beide haben dieselbe Adresse → umlöten (0x3D) oder `oled.init(sda2=18, scl2=19)` |
| **Streifen / Pixelmüll am rechten Rand**, Bild 2 Punkte verschoben | Es ist ein SH1106 (oft 1,3"): `oled.init(chip="SH1106")` |
| Links und rechts vertauscht | `oled.init(swap=True)` |
| Bild steht auf dem Kopf | `oled.init(flip=True)` |
| Unteres halbes Bild fehlt / alles doppelt hoch | 128×32-OLED: `oled.init(height=32)` |
| `KeyError: 'herz'` | `.format()` mit Emoji: `{{herz}}` schreiben (siehe oben) |
| `OLED-FEHLER: Emoji '…' gibt es nicht` | Namen mit `oled.emojis()` nachsehen; die Meldung schlägt ähnliche Namen vor |
| Lauftext ruckelt mit LCD am selben Bus | Der Bus läuft für das LCD langsam (100 kHz). Die OLEDs an eigene Pins hängen: `oled.init(sda=18, scl=19)`, dann laufen sie mit 400 kHz |
| `OLED links antwortet nicht` | Wackelkontakt an SDA/SCL; nach dem nächsten erfolgreichen Senden geht es von selbst weiter |

Beispiele: `examples/einfach/22_oled_text.py`, `23_oled_emojis.py`,
`24_oled_lauftext.py` und `examples/schwer/25_oled_stimmung.py` (LCD-Menü +
zwei OLEDs als Gesicht für einen Reaktionstest).
