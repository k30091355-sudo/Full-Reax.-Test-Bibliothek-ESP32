# tools/skizzen.py
# Erzeugt docs/SKIZZEN.md: Code-Beispiele mit Bildschirm-Skizzen.
#
# Die Skizzen werden NICHT von Hand gezeichnet: Jeder Code-Abschnitt läuft
# im LCD-Emulator (tools/fake_machine.py), der die echten I²C-Bytes wie
# ein HD44780 auswertet. Die Skizze zeigt also genau das, was das LCD
# anzeigen würde – inklusive eigener Zeichen und heller Markierung.
#
#   python tools/skizzen.py            -> schreibt docs/SKIZZEN.md
#   python tools/skizzen.py --print    -> nur anzeigen

import os
import sys
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import fake_machine, fake_network  # noqa: E402

sys.modules["machine"] = fake_machine
sys.modules["network"] = fake_network

import lcdlib  # noqa: E402
from lcdlib import state  # noqa: E402
from lcdlib.core import glyphs  # noqa: E402
from lcdlib.input.cursor import CHAR, NEXT  # noqa: E402
from lcdlib.utils import timing  # noqa: E402

# Darstellung eigener Zeichen in den Text-Skizzen
SYMBOLS = {"bs_l": "◄", "bs_r": "×", "space": "␣", "up": "↑", "down": "↓",
           "bar1": "▏", "bar2": "▎", "bar3": "▍", "bar4": "▌", "check": "✓",
           "heart": "♥", "wifi": "≈", "thermo": "θ", "bell": "♪", "lock": "▣",
           "deg": "°", "Ä": "Ä", "Ö": "Ö", "Ü": "Ü", "\\": "\\", "~": "~"}
for _i in range(6):
    SYMBOLS["bat" + str(_i)] = "▯"
ROM = {0x7E: "→", 0x7F: "←", 0xDF: "°", 0xE1: "ä", 0xEF: "ö", 0xF5: "ü",
       0xE2: "ß", 0xE4: "µ", 0xFF: "█", 0xA5: "·", 0x5C: "¥"}


def _pattern_names():
    m = {}
    for name, sym in SYMBOLS.items():
        m[glyphs.get(name)] = (sym, False)
        m[glyphs.get("inv:" + name)] = (sym, True)
    for ch in list(glyphs._FONT.keys()):
        m[glyphs.get("inv:" + ch)] = (ch, True)
    return m


class Clock:
    t = 1000


def render(emu, pmap):
    """Bildschirm als Rahmen + Liste markierter (hell hinterlegter) Zellen."""
    lines, marks = [], []
    for r in range(emu.rows):
        s = ""
        for x, c in enumerate(emu.codes(r)):
            if c < 8:
                sym, inv = pmap.get(emu.glyph(c), ("#", False))
                if inv:
                    marks.append((r, x, sym))
                s += sym
            elif 0x20 <= c < 0x7E and c != 0x5C:
                s += chr(c)
            else:
                s += ROM.get(c, "?")
        lines.append(s)
    w = emu.cols
    out = ["┌" + "─" * w + "┐"] + ["│" + l + "│" for l in lines] + ["└" + "─" * w + "┘"]
    if marks:
        # Markierung unter dem Rahmen anzeigen
        row = marks[0][0]
        xs = [m[1] for m in marks if m[0] == row]
        bar = [" "] * (w + 2)
        for x in xs:
            bar[x + 1] = "▲"
        out.append("".join(bar).rstrip() + "  hell hinterlegt (Zeile {})".format(row + 1))
    if emu.cursor or emu.blink:
        pos = emu.cursor_pos()
        if pos:
            out.append("Cursor: Spalte {}, Zeile {}{}".format(pos[0] + 1, pos[1] + 1,
                       " (blinkt)" if emu.blink else ""))
    if not emu.backlight:
        out.append("(Beleuchtung aus)")
    return "\n".join(out)


class Runner:
    def __init__(self):
        self.pmap = _pattern_names()
        self.clock = Clock()
        self.script = []
        self.shots = []
        timing.ticks_ms = lambda: self.clock.t
        timing.ticks_diff = lambda a, b: a - b
        timing.sleep_ms = self.sleep

    def sleep(self, ms):
        self.clock.t += max(1, int(ms))
        self.steps += 1
        if self.steps > 50000:
            raise RuntimeError("Endlosschleife, Rest-Skript: {}".format(self.script[:3]))
        nav = state.nav
        active = (nav is not None and nav.running) or state.buttons.waiting
        if not active or not self.script:
            return
        item = self.script[0]
        if isinstance(item, tuple) and item[0] == "wait":
            if item[1] <= 0:
                self.script.pop(0)
            else:
                self.script[0] = ("wait", item[1] - ms)
            return
        if isinstance(item, tuple) and item[0] == "snap":
            self.script.pop(0)
            if nav and nav.dirty and nav.stack:
                nav.draw()
            self.shots.append((item[1], render(self.emu, self.pmap)))
            return
        if isinstance(item, tuple) and item[0] == "sel":
            cur = nav.current()
            if not hasattr(cur, "cursor"):
                return
            if item[1] == "-->":
                cur.cursor.select(None, NEXT)
            elif item[1] == "DEL":
                cur.cursor.select(None, "delete")
            else:
                cur.cursor.select(item[1], CHAR)
            nav.dirty = True
            self.script.pop(0)
            return
        self.script.pop(0)
        state.buttons.inject(item)

    def run(self, code, keys=(), size=(20, 4), snap_end=None, setup=""):
        cols, rows = size
        fake_machine.reset()
        fake_network.reset()
        self.emu = fake_machine.attach_lcd(cols, rows, 0x27)
        state.buttons.__init__()
        self.script = list(keys)
        self.shots = []
        self.steps = 0
        g = {"lcdlib": lcdlib, "__name__": "__skizze__"}
        full = textwrap.dedent(setup) + textwrap.dedent(code)
        full = full.replace("cols=20, rows=4", "cols={}, rows={}".format(cols, rows))
        exec(compile(full, "<skizze>", "exec"), g)
        if snap_end:
            self.shots.append((snap_end, render(self.emu, self.pmap)))
        leftover = [k for k in self.script if not (isinstance(k, tuple) and k[0] == "wait")]
        if leftover:
            raise RuntimeError("Nicht abgearbeitet: {}".format(leftover))
        return self.shots


INIT = """\
import lcdlib
lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
"""


def S(name):
    return ("snap", name)


def sel(ch):
    return ("sel", ch)


# --------------------------------------------------------------------- Szenen
# (Überschrift, Erklärung, Code, Tasten, Größe, Schnappschuss-Text am Ende)
SECTIONS = []


def section(title, text):
    SECTIONS.append(("h", title, text))


def scene(title, code, keys=(), size=(20, 4), end="Ergebnis", note=None, show_init=False):
    SECTIONS.append(("s", title, code, list(keys), size, end, note, show_init))


section("1. Normale LCD-Befehle", "Text, Position, Ausrichtung, Zahlen und Umlaute – "
        "ohne Menüs, wie bei einer klassischen LCD-Bibliothek.")
scene("Erster Text", """\
lcdlib.print_at(0, 0, "LCD FUNKTIONIERT")
lcdlib.print_at(0, 1, "Grüße aus München!")
lcdlib.print_at(0, 2, "ÄÖÜ äöü ß 23°C")
lcdlib.print_center(3, "MITTE")
""", show_init=True)
scene("Dasselbe auf 16×2", """\
lcdlib.print_at(0, 0, "LCD FUNKTIONIERT")
lcdlib.print_at(0, 1, "Grüße aus Köln!")
""", size=(16, 2))
scene("Zahlen und Ausrichtung", """\
temperatur = 22.456
lcdlib.print_line(0, "MESSWERTE")
lcdlib.print_at(0, 1, "TEMP: {:.1f}°C".format(temperatur))
lcdlib.print_number(1234.5, decimals=2, x=0, y=2, width=10)
lcdlib.print_right(3, "rechtsbündig")
""")
scene("Langer Text mit Umbruch", """\
lcdlib.print_wrap("Dieser lange Text wird automatisch wortweise umgebrochen.")
""")
scene("Cursor sichtbar", """\
lcdlib.print_at(0, 0, "Eingabe:")
lcdlib.set_cursor(9, 0)
lcdlib.cursor_on()
lcdlib.cursor_blink(True)
""")

section("2. Eigene Zeichen und Symbole", "Bis zu 8 eigene Zeichen gleichzeitig. Die "
        "eingebauten Symbole werden automatisch verwaltet.")
scene("Eigenes Zeichen (Herz) und eingebaute Symbole", """\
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
""")

section("3. Auswahlmenüs", "↑/↓ wählen, OK oder → öffnen, ← zurück. Untermenüs bekommen "
        "automatisch Zurück.")
scene("Hauptmenü", """\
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
""", keys=[S("Start"), "down", "down", S("Zweimal ↓ – unten erscheint ↓ (es gibt mehr)"),
           "up", "up", "ok", "down", "down", S("Untermenü mit automatischem Zurück"),
           "ok", "up", "up", "up", "up", "up", "ok"], end=None)
scene("Menü auf 16×2", """\
menu = lcdlib.Menu()              # ohne Titel = ohne Überschrift
menu.add("TEMPERATUR")
menu.add("FEUCHTE")
menu.add("Zurück", lambda: lcdlib.EXIT)
menu.run()
""", keys=["down", S("Ohne Titel: beide Zeilen sind Menüpunkte"), "down", "ok"], size=(16, 2), end=None)
scene("Seitenmodus", """\
menu = lcdlib.Menu("LISTE", mode="page")
for i in range(1, 8):
    menu.add("PUNKT {}".format(i))
menu.run()
""", keys=["right", S("← / → blättert seitenweise, rechts oben die Seite"), "ok"], end=None)
scene("Werte direkt im Menü", """\
menu = lcdlib.Menu("EINSTELLUNGEN")
menu.add_toggle("WLAN", True)
menu.add_list("MODUS", ["AUTO", "MANUELL", "AUS"])
menu.add_range("HELLIGKEIT", 50, 0, 100, step=10, unit="%")
menu.add("SPEICHERN", lambda: lcdlib.EXIT)
menu.run()
print(menu.values())
""", keys=["down", "right", "down", "right", "right",
           S("MODUS → MANUELL, HELLIGKEIT → 70 %"), "down", "ok"], end=None)

section("4. Buchstabentastatur", "Die ausgewählte Taste ist hell hinterlegt. ␣ = "
        "Leerzeichen, ◄× = Löschen, <-- zurück, --> fertig.")
scene("Name eingeben", """\
name = lcdlib.input_text("NAME", max_length=10)
""", keys=[sel("M"), "ok", sel("A"), "ok", sel("X"), S("„MA“ getippt, X ausgewählt"),
           "ok", sel("-->"), S("--> ausgewählt (fertig)"), "ok"], end=None)
scene("Buchstabentastatur auf 16×2", """\
name = lcdlib.input_text("NAME")
""", keys=[sel("K"), S("Nur eine Tastaturzeile sichtbar – sie scrollt mit"), sel("Ü"),
           S("Zweite Zeile mit Ä Ö Ü ß"), sel("-->"), "ok"], size=(16, 2), end=None)

section("5. Zahlentastatur", "Eigenes Raster mit Ziffern und Löschen. Bereich wird geprüft.")
scene("Alter eingeben", """\
alter = lcdlib.input_number("ALTER", min_value=1, max_value=99)
""", keys=[sel("4"), "ok", sel("2"), "ok", S("Rechts oben der erlaubte Bereich"),
           sel("-->"), "ok"], end=None)
scene("Zu großer Wert", """\
alter = lcdlib.input_number("ALTER", min_value=1, max_value=99)
""", keys=[sel("1"), "ok", sel("2"), "ok", sel("0"), "ok", sel("-->"), "ok",
           S("Meldung statt Absturz"), ("wait", 1500), sel("DEL"), "ok",
           S("Letzte Ziffer gelöscht"), sel("-->"), "ok"],
      end=None)
scene("PIN (verdeckt)", """\
pin = lcdlib.input_pin("PIN", length=4)
""", keys=[sel("1"), "ok", sel("2"), "ok", sel("3"), "ok", S("Ziffern als *"),
           sel("4"), "ok", sel("-->"), "ok"], end=None)
scene("Zahlentastatur auf 16×2", """\
wert = lcdlib.input_number("WERT", min_value=-50, max_value=50)
""", keys=[sel("7"), "ok", S("16×2: mit Vorzeichen-Taste"), sel("-->"), "ok"],
      size=(16, 2), end=None)

section("6. Formulare", "Mehrere Eingaben nacheinander. <-- geht einen Schritt zurück, "
        "--> zum nächsten.")
scene("Anmeldung", """\
form = lcdlib.Form(confirm=True)
form.add_text("NAME", max_length=8)
form.add_option("KLASSE", ["5A", "5B", "6A"])
form.add_yes_no("NEWSLETTER")
werte = form.run()
""", keys=[sel("E"), "ok", sel("V"), "ok", sel("A"), "ok", sel("-->"), "ok",
           "down", S("Schritt 2: Auswahl"), "ok", S("Schritt 3: Ja/Nein"), "ok",
           S("Zusammenfassung – ↓ zeigt: es gibt mehr"), "down",
           S("Mit ↓ weiterblättern"), "ok"], end=None)
scene("Formular auf 16×2", """\
form = lcdlib.Form(confirm=True)
form.add_option("KLASSE", ["5A", "5B"])
form.add_yes_no("NEWSLETTER")
werte = form.run()
""", keys=[S("Auswahl: ← / → zeigen die Richtung"), "ok", "ok",
           S("Zusammenfassung: oben blättert ↓ durch die Werte"), "down",
           S("1. Wert"), "ok"], size=(16, 2), end=None)

section("7. Dialoge", "Fertige Abfragen mit einer Zeile Code.")
scene("Ja/Nein-Frage", """\
if lcdlib.confirm("DATEI LÖSCHEN?"):
    lcdlib.message("GELÖSCHT")
""", keys=[S("JA ist vorausgewählt"), "down", "ok"], end=None)
scene("Meldung", """\
lcdlib.message("GESPEICHERT", title="INFO", seconds=None)
""", keys=[S("Wartet auf eine Taste"), "ok"], end=None)
scene("Warnung", """\
lcdlib.alert("AKKU FAST LEER")
""", keys=[S("Mit Titel"), "ok"], end=None)
scene("Schalter", """\
licht = lcdlib.toggle("LICHT", False)
""", keys=["right", S("← / → schaltet"), "ok"], end=None)
scene("Auswahl", """\
farbe = lcdlib.selector("FARBE", ["ROT", "GRÜN", "BLAU"])
""", keys=["down", S("↑ / ↓ wählt"), "ok"], end=None)
scene("Zähler", """\
wert = lcdlib.counter("HELLIGKEIT", 50, 0, 100, step=5, unit="%")
""", keys=["up", "up", S("↑/↓ ±5, ←/→ ±50"), "ok"], end=None)

section("8. Anzeigen", "Fortschritt, Status und Werte – ohne zu warten.")
scene("Fortschrittsbalken", """\
lcdlib.progress(65, label="KOPIEREN")
""")
scene("Status-Übersicht", """\
lcdlib.status([("TEMP", "23.5°C"), ("FEUCHTE", "48%"), ("WLAN", "OK")], title="STATION")
""")
scene("Uhr", """\
lcdlib.clock(0, 0, seconds=True, date=True)
""")

section("9. Seiten", "Eigene Bildschirme mit Live-Werten und eigenen Tasten.")
scene("Live-Seite", """\
messung = [21.5]

def zeichnen(lcd):
    lcdlib.print_at(0, 1, "TEMP: {:.1f}°C".format(messung[0]))
    lcdlib.print_at(0, 3, "OK = MESSEN")

def messen():
    messung[0] += 0.7

seite = lcdlib.Page("LIVE", draw=zeichnen, refresh_ms=1000)
seite.on("ok", messen)
lcdlib.open_page(seite)
""", keys=["ok", S("Nach einmal OK"), "left"], end=None)

section("10. SD-Karte", "Dateiauswahl und Textansicht direkt am LCD.")
scene("Datei wählen", """\
from lcdlib import sd
sd.init(folder="/tmp/skizze_sd")
sd.write("notiz.txt", "Hallo SD-Karte!\\nZeile 2\\nZeile 3")
sd.log("messung.csv", [("Temperatur", 22.5)])
sd.mkdir("archiv")
datei = sd.choose_file()
""", keys=[S("Ordner zuerst, dann Dateien"), "down", "down", "ok"], end=None)

section("11. WLAN", "Fortschritt beim Verbinden wird automatisch angezeigt.")
scene("Verbunden", """\
import lcdlib.transfer as transfer
transfer.connect("MeinWLAN", "passwort")
""")

section("12. Umstieg von anderen Bibliotheken", "Alter Code läuft weiter – "
        "Umlaute gehen jetzt auch.")
scene("Arduino-Befehle (LiquidCrystal_I2C)", """\
from lcdlib.compat import LiquidCrystal_I2C
lcd = LiquidCrystal_I2C(0x27, 20, 4)
lcd.init()
lcd.backlight()
lcd.setCursor(0, 0)
lcd.print("Arduino-Stil")
lcd.setCursor(0, 1)
lcd.print("Grüße!")
""")


def build():
    import shutil
    shutil.rmtree("/tmp/skizze_sd", ignore_errors=True)
    r = Runner()
    out = ["# Skizzen und Code-Beispiele", "",
           "Alle Bildschirme auf dieser Seite wurden **automatisch erzeugt**: Der Code "
           "darüber lief im LCD-Emulator (`tools/fake_machine.py`), der die echten "
           "I²C-Bytes wie ein HD44780-LCD auswertet. Die Skizzen zeigen also genau, was "
           "das LCD anzeigen würde.", "",
           "Neu erzeugen: `python tools/skizzen.py`", "",
           "Zeichen in den Skizzen: `▲` = hell hinterlegte Taste (Markierung), "
           "`◄×` = Löschtaste, `␣` = Leerzeichen-Taste, `→` Menü-Pfeil, "
           "`↑ ↓` = es gibt mehr Einträge.", "",
           "Alle Beispiele beginnen mit:", "", "```python", INIT.rstrip(), "```", ""]
    for item in SECTIONS:
        if item[0] == "h":
            out += ["", "---", "", "## " + item[1], "", item[2], ""]
            continue
        _, title, code, keys, size, end, note, show_init = item
        try:
            shots = r.run(code, keys, size, end, setup=INIT)
        except Exception as e:
            raise RuntimeError("Szene '{}': {}".format(title, e))
        out += ["### {} ({}×{})".format(title, size[0], size[1]), "", "```python",
                code.rstrip(), "```", ""]
        for caption, pic in shots:
            if caption:
                out.append("*{}*".format(caption))
            out += ["```", pic, "```", ""]
        if note:
            out += [note, ""]
    shutil.rmtree("/tmp/skizze_sd", ignore_errors=True)
    return "\n".join(out) + "\n"


def main():
    text = build()
    if "--print" in sys.argv:
        print(text)
        return
    path = os.path.join(ROOT, "docs", "SKIZZEN.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("geschrieben:", path)


if __name__ == "__main__":
    main()
