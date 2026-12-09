# KI-Support für lcdlib (mit Ollama)

Eine Chat-Webseite, die Fragen zur Bibliothek beantwortet – mit einer KI, die
**auf deinem eigenen PC** läuft (Ollama). Kostenlos, ohne Konto, ohne
API-Schlüssel, ohne dass Daten ins Internet gehen.

So funktioniert es: Zu jeder Frage sucht `server.py` die passenden Stellen aus
der Doku (`docs/BEFEHLE.md`, `docs/ANLEITUNG.md`, `docs/HARDWARE.md`,
`README.md` …) und aus `support/wissen.md` (häufige Fragen und Fehler) heraus
und gibt sie der KI mit. Unter jeder Antwort steht, aus welchen Stellen sie
kommt.

> Die KI kann trotzdem Fehler machen – Code immer selbst ausprobieren.

## Einmalig einrichten (Windows)

1. **Ollama installieren:** <https://ollama.com> → *Download for Windows* →
   Installer ausführen. Ollama läuft danach im Hintergrund (Symbol unten rechts).
2. **Modell herunterladen:** Eingabeaufforderung öffnen (Windows-Taste, `cmd`,
   Enter) und eingeben:
   ```
   ollama pull gemma3:4b
   ```
   Das lädt ca. 3 GB herunter. Danach kurz testen: `ollama run gemma3:4b`,
   eine Frage stellen, mit `/bye` beenden.
3. **Python:** `start_support.bat` benutzt automatisch das Python, das in
   **Thonny** eingebaut ist. Ein extra Python ist nicht nötig, Zusatzpakete
   auch nicht.

### Welches Modell?

| Modell | Download | Braucht etwa | Hinweis |
|---|---|---|---|
| `gemma3:4b` | 3 GB | 8 GB RAM | Standard, gutes Deutsch |
| `qwen2.5-coder:7b` | 5 GB | 16 GB RAM | besser bei Code, langsamer |
| `gemma3:1b` | 1 GB | 4 GB RAM | für schwache PCs, ungenauer |

Ein anderes Modell wählst du beim Start: `python server.py --model qwen2.5-coder:7b`
(vorher mit `ollama pull …` herunterladen). Mit Grafikkarte (NVIDIA/AMD)
antwortet Ollama deutlich schneller.

## Starten

- **Doppelklick auf `support\start_support.bat`** – der Browser öffnet sich mit
  <http://localhost:8080>.
- Oder in Thonny (*Lokales Python 3*) `support\server.py` öffnen und ▶ drücken,
  dann im Browser <http://localhost:8080> öffnen.

Beenden: Fenster schließen oder Strg+C (in Thonny: STOP).

## Auch auf dem Handy oder anderen PCs im WLAN

```
python server.py --lan
```

Das Fenster zeigt dann eine Adresse wie `http://192.168.178.24:8080`, die
andere Geräte **im gleichen WLAN** öffnen können. Fragt die Windows-Firewall
nach: *Private Netzwerke* erlauben.

Läuft nur, solange dein PC an ist. Besucher im WLAN haben ein
Token-Guthaben (siehe unten).

## Bilder, Aufwand und Tokens

**Bilder:** Mit 📷 (oder Strg+V, oder einfach ins Fenster ziehen) ein Foto
vom Aufbau, vom LCD oder einen Screenshot von Thonny mitschicken – bis zu 4
pro Frage. Die Bilder werden vorher automatisch verkleinert. Das Modell muss
Bilder können: `gemma3:4b` kann es, `gemma3:1b` nicht.

Bei „Normal“ und „Gründlich“ **schreibt die KI zuerst den Text auf dem Bild
ab** (Fehlermeldung, Code, LCD-Text). Diesen Text prüft dann das Programm
sicher – genau wie eingetippten Code: Fehlermeldungen werden erkannt,
Tippfehler in Befehlen gefunden. Danach geht die KI ein Foto vom Aufbau Kabel
für Kabel durch (GND, VCC, SDA 21, SCL 22, Taster, Piezo) und sagt ehrlich,
was sie nicht sicher erkennt. Abschalten (schneller, aber ungenauer):
`python server.py --ohne-abschreiben`.

**Aufwand** (über dem Eingabefeld, wird gemerkt):

| Stufe | Antwort | kostet |
|---|---|---|
| ⚡ Schnell | sehr kurz, weniger Doku – am schnellsten | ×1 |
| Normal | wie bisher | ×1,5 |
| 🔍 Gründlich | denkt zuerst nach (aufklappbar: „💭 So habe ich nachgedacht“), prüft den Code Zeile für Zeile, erklärt Schritt für Schritt, mehr Doku – dauert länger | ×2,5 |

Für „Schnell“ oder „Gründlich“ kann auch ein anderes Modell benutzt werden:
`python server.py --model-schnell gemma3:1b --model-gruendlich qwen2.5-coder:7b`

**Tokens:** Jeder PC (genauer: jeder Browser) hat ein Guthaben von
**20 000 Tokens**, das **alle 120 Minuten wieder voll** wird. Oben rechts
steht, wie viel noch übrig ist und wann es wieder voll ist.

- Eine Frage kostet: (Länge der Frage + Länge der Antwort) × Aufwand
- Ein Bild kostet 600 Tokens
- Das reicht für etwa **10 Bilder und 30 Minuten Fragen** (Normal)
- Damit niemand mit einem Inkognito-Fenster schummelt, hat ein
  Internetanschluss (z. B. die ganze Schule) zusammen höchstens 5 × 20 000.
- **Dein eigener PC** (<http://localhost:8080>) ist **unbegrenzt**.
- Startet `server.py` neu, sind alle Guthaben wieder voll.

Anders einstellen (auch hinten an `start_support.bat` anhängbar):

```
python server.py --tokens 30000 --minuten 60 --bild-kosten 400
python server.py --lokal-begrenzt      (auch der eigene PC zählt – zum Ausprobieren)
```

## Über das Internet erreichbar (Cloudflare-Link)

So bekommen andere einen Link zu deinem Support (ohne Cloudflare-Konto).

**Einmalig:** `cloudflared` für Windows herunterladen
(<https://github.com/cloudflare/cloudflared/releases>, Datei
`cloudflared-windows-amd64.exe`). Sie landet meist im Ordner „Downloads“.

**Jedes Mal:**

1. `support\start_support.bat` doppelklicken – dieses Fenster offen lassen.
2. **PowerShell** öffnen (Startmenü → „PowerShell“) und in den Ordner mit
   der Datei wechseln:
   ```
   cd $HOME\Downloads
   ```
3. Den Tunnel starten:
   ```
   .\cloudflared-windows-amd64.exe tunnel --url http://127.0.0.1:8080
   ```
   Tipp: `.\cloudf` tippen und die **Tab-Taste** drücken – PowerShell
   ergänzt den Namen.
4. Nach ein paar Sekunden steht ein Kasten im Fenster:
   ```
   |  Your quick Tunnel has been created! Visit it at ...  |
   |  https://irgendwas-irgendwas-irgendwas.trycloudflare.com  |
   ```
   **Diesen Link** öffnen bzw. weitergeben. `Registered tunnel connection`
   darunter heißt: die Verbindung steht. Der Link kann bis zu einer Minute
   brauchen, bis er geht – bei „Server nicht gefunden“ kurz warten und neu
   laden.

**Wichtig:**

- **Beide Fenster offen lassen** (Support und PowerShell). Strg+C oder
  Schließen beendet den Link. Außerdem müssen PC und Ollama laufen.
- **Jeder Start gibt einen neuen Link.** Der alte geht danach nicht mehr –
  den neuen weitergeben.
- **`127.0.0.1` schreiben, nicht `localhost`.** Mit `localhost` versucht
  cloudflared `[::1]:8080`, der Support hört dort nicht → Fehler
  „connectex … actively refused“.
- Wird `start_support.bat` neu gestartet (z. B. nach einem Update), läuft
  der Tunnel weiter – Link einfach neu laden.
- Jeder mit dem Link kann fragen – dafür gibt es das Token-Guthaben.

Kürzer geht es, wenn du die Datei einmal umbenennst:
`Rename-Item cloudflared-windows-amd64.exe cloudflared.exe` – danach reicht
`.\cloudflared.exe tunnel --url http://127.0.0.1:8080`.

## Was die KI gerade macht

Über jeder Antwort steht in kleiner Schrift, was der Support gerade tut –
der aktuelle Schritt dreht sich, fertige bekommen ein ✓:

```
✓ Ich lese deine Frage …
✓ Ich schaue mir die Fehlermeldung an: NameError
✓ Ich prüfe deinen Code (12 Zeilen) …
✓ Code geprüft: 1 Fehler, 2 Hinweis(e)
✓ Ich habe in der Doku nachgeschaut: „Ton – sound“ · „Lautsprecher“
◌ Ich schreibe die Antwort …
```

Die Suche in der Doku verzeiht Tippfehler („lautsprechr“, „lauftxet“) und
kennt andere Wörter fürs selbe Thema (Buzzer → Ton, Smiley → Emoji,
Knopf → Taster). Füllwörter wie „hi“, „also“, „welchen Code brauche ich“
zählen dabei nicht mit.

## Code-Prüfung (ohne KI)

Eingefügter Code wird **automatisch geprüft**, bevor die KI antwortet – wie
von einem Compiler, ohne ihn auszuführen. Das Ergebnis steht als Kasten
über der Antwort und wird der KI als sichere Grundlage mitgegeben. Gefunden
werden z. B.:

- Befehle und Parameter, die es nicht gibt (`lcdlib.mesage`, `secnds=2`,
  `adress=`) – mit „Meintest du …?“ und der richtigen Schreibweise
- zu wenige/zu viele Werte bei lcdlib-Befehlen und eigenen Funktionen
- **Menü-Kreise**: `Hauptmenü()` aus einem Untermenü aufrufen, Funktion ruft
  sich selbst auf → Menüs liegen doppelt, „maximum recursion depth“
- `menu.add("Text", Funktion())` mit Klammern, Menüfunktionen mit Parametern
- fehlendes `global` (UnboundLocalError), Werte, die nur lokal geändert werden
- Tippfehler bei Variablen und in `global`-Zeilen, fehlende `import`-Zeilen
- `RK.value` ohne `()`, `menu.run()` ohne den Wert zu speichern
- Pins: doppelt benutzt, Eingangs-Pins (34–39) als Ausgang, Flash-Pins (6–11)
- **Menüs ohne Ausgang**: `Zurück=False` und jeder Punkt startet nur eine
  Funktion → nach der Funktion ist man wieder im selben Menü, der Code nach
  `menu.run()` läuft nie
- Syntaxfehler wie `break` außerhalb einer Schleife

**Tippfehler in Befehlen** (`lcdlib.print_cenntral`, `menu.ad`,
`piezo.pieps`) erkennt das Programm sicher und zeigt sie in einem **grünen
Kasten „✔ Tippfehler sicher erkannt (ohne KI)“** – mit deiner Zeile
(durchgestrichen) und der richtigen Zeile darunter. Ist der Vorschlag nicht
ganz sicher, erscheint kein grüner Kasten; dann hilft die KI.

**Auch die KI wird geprüft:** Benutzt sie in ihrer Antwort einen Befehl oder
Parameter, den es nicht gibt (z. B. `lcdlib.blink()`), **schreibt sie die
Antwort automatisch neu** – mit der Liste der falschen Befehle. Über der
Antwort steht dann „🔧 Automatisch korrigiert“. Ist auch die zweite Fassung
falsch, erscheint unter der Antwort ein roter Kasten „⚠ Achtung – hier hat
sich die KI vertan“ mit der richtigen Schreibweise. Abschalten:
`python server.py --ohne-korrektur`.

**🔎 Nur prüfen** (über dem Eingabefeld) prüft sofort, ganz ohne KI – das
kostet **keine Tokens**. Die Zeilennummern stimmen mit Thonny überein, wenn
das ganze Programm eingefügt wird.

Auch am PC in der Eingabeaufforderung:

```
python support/pruefer.py mein_programm.py
python support/pruefer.py --befehl menu.add      (Befehl nachschlagen)
```

**Lange Programme:** Der Prüfer sieht immer das ganze Programm. Die KI
bekommt bei sehr langen Programmen die wichtigen Funktionen ganz (die aus
der Frage/dem Traceback, die mit Fehlern, und ihre Nachbarn), die anderen
gekürzt. Bei „🔍 Gründlich“ bekommt sie bis zu 16 000 Zeichen Code.

**Alle Befehle:** Die KI kennt jeden Befehl der Bibliothek mit genauen
Parametern ([docs/API.md](../docs/API.md), automatisch aus dem Quellcode).
Fragt man nach einem Befehl, den es nicht gibt, sagt sie das – statt ihn zu
erfinden.

## Wissen erweitern

- Neue häufige Fragen einfach in **`support/wissen.md`** ergänzen (Überschrift
  `## …` und darunter Erklärung und Code). Nach einem Neustart von
  `server.py` kennt die KI sie.
- Welche Dateien benutzt werden, steht in `server.py` in der Liste `SOURCES`.
- Nach Änderungen an der Bibliothek: `python tools/api_doku.py` (aktualisiert
  docs/API.md) und `python tools/fehler_doku.py` (docs/FEHLER.md und docs/fehlerliste.html).
  Die Fehlerliste zum Suchen gibt es auch über den Server: Knopf **🔎 Fehlerliste** oben
  auf der Support-Seite (Adresse `/fehler`, ohne KI, kostet keine Tokens).

## Wenn es nicht klappt

| Meldung | Lösung |
|---|---|
| „Ollama läuft nicht“ | Ollama starten (Startmenü → Ollama) |
| „Das Modell … ist nicht installiert“ | `ollama pull gemma3:4b` ausführen |
| Seite zeigt alten Stand (z. B. weniger Doku-Abschnitte als das Fenster, keine 📷-Taste) | Ein alter Support läuft noch im Hintergrund: alle Support-Fenster schließen; in PowerShell `netstat -ano \| findstr :8080`, dann `taskkill /PID <Nummer> /F`; neu starten, im Browser Strg+F5 |
| „Port 8080 ist schon belegt“ | `python server.py --port 8081` und <http://localhost:8081> öffnen |
| Antworten sehr langsam | Stufe „⚡ Schnell“, kleineres Modell (`gemma3:1b`) oder PC mit Grafikkarte |
| „… kann keine Bilder ansehen“ | Modell mit Bildern nehmen: `gemma3:4b` |
| „Deine Tokens sind aufgebraucht“ | warten bis zur angezeigten Uhrzeit, oder `--tokens` erhöhen |
| cloudflared: „connectex … refused“ / `dial tcp [::1]:8080` | `--url http://127.0.0.1:8080` statt `localhost`; läuft `start_support.bat`? |
| PowerShell: „.\cloudflared.exe … wurde nicht als Name … erkannt“ | Datei heißt anders: `dir *cloudflare*` zeigt den Namen, meist `.\cloudflared-windows-amd64.exe`; in den richtigen Ordner wechseln (`cd $HOME\Downloads`) |
| Browser: „Server nicht gefunden“ bei `….trycloudflare.com` | Link ist alt (Tunnel wurde beendet/neu gestartet) → neuen Link aus dem PowerShell-Fenster nehmen; oder kurz warten, neue Links brauchen bis zu einer Minute |
| Antwort erfindet Befehle | größeres Modell nehmen; Frage genauer stellen; fehlendes Wissen in `wissen.md` ergänzen |
