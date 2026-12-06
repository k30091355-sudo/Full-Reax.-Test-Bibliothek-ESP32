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

Fürs ganze Internet ist der Server **nicht** gedacht: Jeder, der die Seite
erreicht, könnte deinen PC rechnen lassen. Außerdem läuft er nur, solange
dein PC an ist.

## Wissen erweitern

- Neue häufige Fragen einfach in **`support/wissen.md`** ergänzen (Überschrift
  `## …` und darunter Erklärung und Code). Nach einem Neustart von
  `server.py` kennt die KI sie.
- Welche Dateien benutzt werden, steht in `server.py` in der Liste `SOURCES`.

## Wenn es nicht klappt

| Meldung | Lösung |
|---|---|
| „Ollama läuft nicht“ | Ollama starten (Startmenü → Ollama) |
| „Das Modell … ist nicht installiert“ | `ollama pull gemma3:4b` ausführen |
| „Port 8080 ist schon belegt“ | `python server.py --port 8081` und <http://localhost:8081> öffnen |
| Antworten sehr langsam | kleineres Modell (`gemma3:1b`) oder PC mit Grafikkarte |
| Antwort erfindet Befehle | größeres Modell nehmen; Frage genauer stellen; fehlendes Wissen in `wissen.md` ergänzen |
