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

**Aufwand** (über dem Eingabefeld, wird gemerkt):

| Stufe | Antwort | kostet |
|---|---|---|
| ⚡ Schnell | sehr kurz, weniger Doku – am schnellsten | ×1 |
| Normal | wie bisher | ×1,5 |
| 🔍 Gründlich | prüft den Code Zeile für Zeile, erklärt Schritt für Schritt, mehr Doku – dauert länger | ×2,5 |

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

Erst `start_support.bat` starten, dann in einer **zweiten**
Eingabeaufforderung:

```
cloudflared tunnel --url http://127.0.0.1:8080
```

Wichtig: `127.0.0.1` schreiben, nicht `localhost` – sonst kommt
„connectex: No connection could be made …“. Der Link
`https://….trycloudflare.com` steht im Fenster und ändert sich bei jedem
Start. Er geht nur, solange PC, Ollama, der Support und das
cloudflared-Fenster laufen. Jeder mit dem Link kann fragen – dafür gibt es
das Token-Guthaben.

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

**Auch die KI wird geprüft:** Benutzt sie in ihrer Antwort einen Befehl oder
Parameter, den es nicht gibt (z. B. `lcdlib.blink()`), erscheint unter der
Antwort ein roter Kasten „⚠ Achtung – hier hat sich die KI vertan“ mit der
richtigen Schreibweise.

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
  docs/API.md) und `python tools/fehler_doku.py` (docs/FEHLER.md).

## Wenn es nicht klappt

| Meldung | Lösung |
|---|---|
| „Ollama läuft nicht“ | Ollama starten (Startmenü → Ollama) |
| „Das Modell … ist nicht installiert“ | `ollama pull gemma3:4b` ausführen |
| „Port 8080 ist schon belegt“ | `python server.py --port 8081` und <http://localhost:8081> öffnen |
| Antworten sehr langsam | Stufe „⚡ Schnell“, kleineres Modell (`gemma3:1b`) oder PC mit Grafikkarte |
| „… kann keine Bilder ansehen“ | Modell mit Bildern nehmen: `gemma3:4b` |
| „Deine Tokens sind aufgebraucht“ | warten bis zur angezeigten Uhrzeit, oder `--tokens` erhöhen |
| cloudflared: „connectex … refused“ | `--url http://127.0.0.1:8080` statt `localhost`; läuft `start_support.bat`? |
| Antwort erfindet Befehle | größeres Modell nehmen; Frage genauer stellen; fehlendes Wissen in `wissen.md` ergänzen |
