# tools/anleitung_bilder.py
# Zeichnet die Bilder für docs/ANLEITUNG.md (Thonny) und
# docs/ANLEITUNG_CMD.md (Eingabeaufforderung), Windows, Schritt für Schritt,
# als SVG nach docs/bilder/. Es sind vereinfachte Zeichnungen, keine
# Bildschirmfotos: echte Fenster können je nach Windows-Version etwas
# anders aussehen.
#
#   python tools\anleitung_bilder.py

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "bilder")

FONT = "Segoe UI, Arial, Helvetica, sans-serif"
MONO = "Consolas, 'Courier New', monospace"
RED = "#d62828"
BLUE = "#0067c0"
GREEN = "#1a7f37"


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Pic:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.parts = []
        self.add('<rect width="{}" height="{}" fill="#dfe6ee"/>'.format(w, h + 20))

    def add(self, s):
        self.parts.append(s)

    # -------------------------------------------------- Grundformen
    def rect(self, x, y, w, h, fill="#fff", stroke="#9aa5b1", r=4, sw=1):
        self.add('<rect x="{}" y="{}" width="{}" height="{}" rx="{}" fill="{}" stroke="{}" '
                 'stroke-width="{}"/>'.format(x, y, w, h, r, fill, stroke, sw))

    def text(self, x, y, s, size=14, fill="#1b1b1b", weight="normal", anchor="start",
             font=FONT):
        self.add('<text x="{}" y="{}" font-family="{}" font-size="{}" fill="{}" '
                 'font-weight="{}" text-anchor="{}" xml:space="preserve">{}</text>'
                 .format(x, y, font, size, fill, weight, anchor, esc(s)))

    def line(self, x1, y1, x2, y2, stroke="#9aa5b1", sw=1):
        self.add('<line x1="{}" y1="{}" x2="{}" y2="{}" stroke="{}" stroke-width="{}"/>'
                 .format(x1, y1, x2, y2, stroke, sw))

    # -------------------------------------------------- Fenster-Bausteine
    def window(self, x, y, w, h, title, dark=False, icon=None):
        bg = "#0c0c0c" if dark else "#ffffff"
        bar = "#1f1f1f" if dark else "#f3f3f3"
        fg = "#ffffff" if dark else "#1b1b1b"
        self.add('<rect x="{}" y="{}" width="{}" height="{}" rx="8" fill="{}" stroke="#6b7785" '
                 'filter="url(#schatten)"/>'.format(x, y, w, h, bg))
        self.add('<path d="M{0} {1} h{2} a8 8 0 0 1 8 8 v24 h-{3} v-24 a8 8 0 0 1 8 -8 z" '
                 'fill="{4}"/>'.format(x + 8, y, w - 16, w, bar))
        tx = x + 14
        if icon == "cmd":
            self.rect(x + 12, y + 9, 18, 14, fill="#000", stroke="#888", r=2)
            self.text(x + 14, y + 20, ">_", 9, "#fff", font=MONO)
            tx = x + 38
        elif icon == "ordner":
            self.add('<path d="M{0} {1} h7 l2 2 h9 v11 h-18 z" fill="#f2c94c"/>'.format(x + 12, y + 10))
            tx = x + 38
        self.text(tx, y + 21, title, 12, fg)
        for i, sym in enumerate(("✕", "□", "─")):
            self.text(x + w - 22 - i * 40, y + 21, sym, 12, fg, anchor="middle")
        return y + 32

    def button(self, x, y, w, h, label, primary=False, size=14):
        if primary:
            self.rect(x, y, w, h, fill=BLUE, stroke=BLUE, r=4)
            self.text(x + w / 2, y + h / 2 + 5, label, size, "#fff", anchor="middle")
        else:
            self.rect(x, y, w, h, fill="#fbfbfb", stroke="#8a8a8a", r=4)
            self.text(x + w / 2, y + h / 2 + 5, label, size, anchor="middle")

    def checkbox(self, x, y, label, checked=True, size=14):
        if checked:
            self.rect(x, y - 13, 16, 16, fill=BLUE, stroke=BLUE, r=3)
            self.add('<path d="M{} {} l4 4 l8 -9" fill="none" stroke="#fff" stroke-width="2"/>'
                     .format(x + 3, y - 5))
        else:
            self.rect(x, y - 13, 16, 16, fill="#fff", stroke="#666", r=3)
        self.text(x + 24, y, label, size)

    def addressbar(self, x, y, w, text, focus=False):
        self.rect(x, y, w, 26, fill="#fff", stroke=BLUE if focus else "#b8c0c8", r=4,
                  sw=2 if focus else 1)
        self.text(x + 10, y + 18, text, 13)

    def browser(self, x, y, w, h, url):
        top = self.window(x, y, w, h, "")
        self.text(x + 14, y + 21, "Browser", 12, "#555")
        self.rect(x + 10, top + 6, w - 20, 26, fill="#eef1f4", stroke="#cfd6dd", r=13)
        self.text(x + 30, top + 24, "🔒 " + url, 13, "#333")
        return top + 40

    def cmd(self, x, y, w, h, lines, title="Eingabeaufforderung"):
        top = self.window(x, y, w, h, title, dark=True, icon="cmd")
        yy = top + 22
        for ln in lines:
            color = "#cccccc"
            if isinstance(ln, tuple):
                ln, color = ln
            self.text(x + 12, yy, ln, 13, color, font=MONO)
            yy += 19
        return yy

    def explorer(self, x, y, w, h, path, items, address_text=None, focus=False, sel=None):
        top = self.window(x, y, w, h, path.split("\\")[-1], icon="ordner")
        self.text(x + 14, top + 22, "←  →  ↑", 14, "#555")
        self.addressbar(x + 86, top + 6, w - 270, address_text or path, focus)
        self.rect(x + w - 172, top + 6, 160, 26, fill="#fff", stroke="#b8c0c8", r=4)
        self.text(x + w - 162, top + 24, "🔍 Durchsuchen", 12, "#777")
        self.line(x, top + 40, x + w, top + 40, "#e0e0e0")
        self.text(x + 50, top + 62, "Name", 12, "#555")
        self.text(x + w - 200, top + 62, "Typ", 12, "#555")
        yy = top + 88
        rows = []
        for i, (name, kind) in enumerate(items):
            if sel == i:
                self.rect(x + 8, yy - 18, w - 16, 26, fill="#cce4f7", stroke="#99c9ef", r=3)
            if kind == "Dateiordner":
                self.add('<path d="M{0} {1} h7 l2 2 h9 v11 h-18 z" fill="#f2c94c"/>'
                         .format(x + 22, yy - 12))
            elif kind.startswith("ZIP"):
                self.rect(x + 24, yy - 14, 14, 17, fill="#f2c94c", stroke="#b08900", r=1)
                self.line(x + 31, yy - 14, x + 31, yy + 3, "#6b5600", 2)
            else:
                self.rect(x + 24, yy - 14, 14, 17, fill="#fff", stroke="#888", r=1)
            self.text(x + 50, yy, name, 13)
            self.text(x + w - 200, yy, kind, 13, "#555")
            rows.append(yy)
            yy += 28
        return rows

    # -------------------------------------------------- Markierungen
    def cursor(self, x, y, click=False):
        if click:
            for r in (10, 17):
                self.add('<circle cx="{}" cy="{}" r="{}" fill="none" stroke="{}" '
                         'stroke-width="2" opacity="{}"/>'.format(x, y, r, RED, 0.9 if r == 10 else 0.45))
        self.add('<path d="M{0} {1} l0 22 l5 -5 l4 9 l3.5 -1.5 l-4 -9 l7 0 z" fill="#fff" '
                 'stroke="#000" stroke-width="1.4" stroke-linejoin="round"/>'.format(x, y))

    def ring(self, x, y, w, h):
        self.add('<rect x="{}" y="{}" width="{}" height="{}" rx="6" fill="none" stroke="{}" '
                 'stroke-width="3"/>'.format(x, y, w, h, RED))

    def badge(self, x, y, n):
        self.add('<circle cx="{}" cy="{}" r="13" fill="{}" stroke="#fff" stroke-width="2"/>'
                 .format(x, y, RED))
        self.text(x, y + 5, n, 14, "#fff", "bold", "middle")

    def note(self, x, y, w, lines, color=RED):
        h = 12 + 19 * len(lines)
        self.rect(x, y, w, h, fill="#fffbe6", stroke=color, r=6, sw=2)
        for i, s in enumerate(lines):
            self.text(x + 10, y + 21 + 19 * i, s, 14, "#1b1b1b")

    def arrow(self, x1, y1, x2, y2, color=RED):
        self.add('<line x1="{}" y1="{}" x2="{}" y2="{}" stroke="{}" stroke-width="3" '
                 'marker-end="url(#spitze)"/>'.format(x1, y1, x2, y2, color))

    def save(self, name):
        head = ('<svg xmlns="http://www.w3.org/2000/svg" width="{0}" height="{1}" '
                'viewBox="0 0 {0} {1}" role="img"><title>{2}</title><defs>'
                '<filter id="schatten" x="-5%" y="-5%" width="110%" height="115%">'
                '<feDropShadow dx="0" dy="3" stdDeviation="4" flood-opacity="0.25"/></filter>'
                '<marker id="spitze" markerWidth="10" markerHeight="10" refX="8" refY="5" '
                'orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="{3}"/></marker></defs>'
                .format(self.w, self.h + 20, esc(self.title), RED))
        footer = ('<text x="{}" y="{}" font-family="{}" font-size="11" fill="#6b7785" '
                  'text-anchor="end">vereinfachte Zeichnung – das echte Fenster kann leicht '
                  'abweichen</text>'.format(self.w - 10, self.h + 12, FONT))
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(head + "".join(self.parts) + footer + "</svg>\n")
        return name


# =================================================================== Bilder

def taskbar(p, y):
    p.rect(0, y, p.w, 48, fill="#eef2f6", stroke="#cdd5dd", r=0)
    cx = p.w / 2 - 60
    for dx in (0, 11):          # Start-Knopf (vier Kacheln)
        for dy in (0, 11):
            p.rect(cx + dx, y + 13 + dy, 10, 10, fill=BLUE, stroke=BLUE, r=1)
    p.rect(cx + 40, y + 11, 150, 26, fill="#fff", stroke="#cdd5dd", r=13)
    p.text(cx + 54, y + 29, "🔍 Suche", 13, "#666")
    return cx + 10, y + 24


def bild_cmd_oeffnen():
    p = Pic(760, 470, "Eingabeaufforderung über das Startmenü öffnen")
    sx, sy = taskbar(p, 410)
    p.rect(170, 20, 420, 370, fill="#f9f9f9", stroke="#b8c0c8", r=8)
    p.rect(190, 38, 380, 34, fill="#fff", stroke=BLUE, r=17, sw=2)
    p.text(210, 61, "🔍  cmd", 15)
    p.text(190, 104, "Höchste Übereinstimmung", 13, "#555", "bold")
    p.rect(190, 116, 380, 64, fill="#e5eef8", stroke="#c3d7ec", r=6)
    p.rect(204, 130, 36, 30, fill="#000", stroke="#888", r=3)
    p.text(208, 151, ">_", 14, "#fff", font=MONO)
    p.text(254, 145, "Eingabeaufforderung", 15, weight="bold")
    p.text(254, 166, "App", 13, "#555")
    p.text(190, 214, "Rechts daneben (je nach Fenstergröße):", 12, "#777")
    p.text(204, 240, "▢  Öffnen", 14)
    p.text(204, 266, "▢  Als Administrator ausführen", 14, "#777")
    p.badge(sx - 26, sy, 1)
    p.badge(176, 54, 2)
    p.badge(176, 148, 3)
    p.cursor(470, 150, click=True)
    p.note(600, 60, 150, ["1  Windows-Taste", "    drücken", "2  cmd tippen", "3  Eingabe-", "    aufforderung", "    anklicken"])
    p.note(370, 300, 210, ["„Als Administrator“", "ist NICHT nötig"], color="#6b7785")
    return p.save("01_cmd_oeffnen.svg")


def bild_python_download():
    p = Pic(760, 420, "Python-Installer auf python.org auswählen")
    top = p.browser(20, 16, 720, 380, "python.org/downloads/windows/")
    p.text(44, top + 34, "Python Releases for Windows", 22, weight="bold")
    p.text(44, top + 70, "Stable Releases", 16, weight="bold")
    p.text(60, top + 100, "•  Python 3.x.y  –  Datum", 15, BLUE)
    links = ["Download Windows installer (64-bit)",
             "Download Windows installer (32-bit)",
             "Download Windows installer (ARM64)",
             "Download Windows embeddable package (64-bit)"]
    for i, s in enumerate(links):
        p.text(84, top + 130 + i * 28, "◦  " + s, 14, BLUE)
    p.ring(76, top + 112, 300, 26)
    p.badge(400, top + 125, 1)
    p.cursor(372, top + 127, click=True)
    p.note(450, top + 160, 270, ["Die oberste, neueste Version", "„Windows installer (64-bit)“",
                                 "anklicken. Die Datei landet im", "Ordner Downloads."])
    return p.save("02_python_download.svg")


def bild_python_installer():
    p = Pic(760, 450, "Python-Installer: Haken bei Add python.exe to PATH")
    top = p.window(60, 16, 640, 410, "Python 3.x.y (64-bit) Setup")
    p.rect(60, top, 150, 378, fill="#2b5b84", stroke="#2b5b84", r=0)
    p.text(135, top + 200, "🐍", 54, anchor="middle")
    p.text(232, top + 40, "Install Python 3.x.y (64-bit)", 20, weight="bold")
    p.text(232, top + 68, "Select Install Now to install Python with default settings,", 13, "#444")
    p.text(232, top + 86, "or choose Customize to enable or disable features.", 13, "#444")
    p.rect(232, top + 104, 420, 64, fill="#f3f7fb", stroke="#c3d7ec", r=4)
    p.text(270, top + 132, "➜  Install Now", 17, BLUE, "bold")
    p.text(296, top + 154, "C:\\Users\\Name\\AppData\\Local\\Programs\\Python\\...", 12, "#555")
    p.text(270, top + 202, "➜  Customize installation", 15, BLUE)
    p.checkbox(232, top + 300, "Use admin privileges when installing py.exe", True)
    p.checkbox(232, top + 334, "Add python.exe to PATH", True, size=15)
    p.ring(224, top + 314, 260, 30)
    p.badge(500, top + 329, 1)
    p.ring(228, top + 108, 412, 56)
    p.badge(640, top + 106, 2)
    p.cursor(450, top + 128, click=True)
    p.note(470, top + 196, 190, ["1  ZUERST diesen", "    Haken setzen!", "2  dann Install Now"])
    return p.save("03_python_installer.svg")


def bild_python_pruefen():
    p = Pic(760, 300, "Python in der Eingabeaufforderung prüfen")
    p.cmd(20, 16, 720, 260, [
        "Microsoft Windows [Version 10.0.xxxxx]",
        "",
        "C:\\Users\\Name>python --version",
        ("Python 3.x.y", "#7ee787"),
        "",
        "C:\\Users\\Name>python -m pip --version",
        ("pip 2x.x from C:\\Users\\Name\\AppData\\Local\\Programs\\Python\\...", "#7ee787"),
        "",
        "C:\\Users\\Name>_",
    ])
    p.note(470, 100, 250, ["Grüne Zeilen = alles richtig.", "Es reicht eine Versions-", "nummer ab 3.8."], GREEN)
    return p.save("04_python_pruefen.svg")


def bild_github_zip():
    # nach dem echten GitHub-Fenster (Stand Dezember 2026, englische Oberfläche)
    p = Pic(820, 540, "Projekt auf GitHub als ZIP herunterladen")
    top = p.browser(20, 16, 780, 510, "github.com/k30091355-sudo/Full-Reax.-Test-Bibliothek-ESP32")
    p.text(44, top + 30, "Full-Reax.-Test-Bibliothek-ESP32", 17, weight="bold")
    p.rect(330, top + 15, 50, 20, fill="#fff", stroke="#d0d7de", r=10)
    p.text(355, top + 29, "Public", 11, "#59636e", anchor="middle")
    p.line(40, top + 48, 780, top + 48, "#d0d7de")
    # Zeile mit main / Branches / Go to file / Add file / Code
    p.rect(44, top + 62, 86, 30, fill="#f6f8fa", stroke="#d0d7de", r=6)
    p.text(56, top + 82, "⑂ main ▾", 13)
    p.text(146, top + 82, "⑂ 2 Branches   ◇ 0 Tags", 13, "#59636e")
    p.rect(392, top + 62, 160, 30, fill="#fff", stroke="#d0d7de", r=6)
    p.text(404, top + 82, "🔍 Go to file", 13, "#59636e")
    p.rect(560, top + 62, 84, 30, fill="#f6f8fa", stroke="#d0d7de", r=6)
    p.text(602, top + 82, "Add file ▾", 13, anchor="middle")
    p.rect(652, top + 62, 104, 30, fill="#1f883d", stroke="#1f883d", r=6)
    p.text(704, top + 82, "<>  Code ▾", 14, "#fff", "bold", "middle")
    p.badge(770, top + 77, 1)
    # Dateiliste
    files = ["docs", "examples", "lcdlib", "pc", "tests", "tools", ".gitattributes",
             ".gitignore", "README.md", "package.json"]
    p.rect(44, top + 104, 360, 30 + 26 * len(files), fill="#fff", stroke="#d0d7de", r=6)
    p.text(58, top + 124, "k30091355-sudo  Merge pull request …", 12, "#59636e")
    for i, f in enumerate(files):
        folder = i < 6
        p.text(60, top + 154 + i * 26, ("📁 " if folder else "📄 ") + f, 14)
    # aufgeklapptes Menü
    mx, my, mw = 420, top + 98, 350
    p.rect(mx, my, mw, 300, fill="#fff", stroke="#d0d7de", r=8)
    p.text(mx + 18, my + 28, "Local", 14, weight="bold")
    p.line(mx + 14, my + 38, mx + 62, my + 38, "#fd8c73", 2)
    p.text(mx + 80, my + 28, "Codespaces", 14)
    p.line(mx, my + 40, mx + mw, my + 40, "#d0d7de")
    p.text(mx + 18, my + 66, ">_  Clone", 14, weight="bold")
    p.text(mx + mw - 22, my + 66, "?", 14, "#59636e", anchor="middle")
    p.rect(mx + 18, my + 78, 214, 28, fill="#f6f8fa", stroke="#d0d7de", r=6)
    p.text(mx + 28, my + 97, "HTTPS     SSH     GitHub CLI", 13)
    p.rect(mx + 18, my + 114, 290, 28, fill="#fff", stroke="#d0d7de", r=6)
    p.text(mx + 28, my + 133, "https://github.com/k30091355-sudo/…", 12, "#59636e")
    p.text(mx + 326, my + 133, "⧉", 15, "#59636e", anchor="middle")
    p.text(mx + 18, my + 164, "Clone using the web URL.", 12, "#59636e")
    p.line(mx, my + 180, mx + mw, my + 180, "#d0d7de")
    p.text(mx + 18, my + 208, "◉  Open in GitHub Copilot app", 14)
    p.text(mx + 18, my + 238, "🖥  Open with GitHub Desktop", 14)
    p.text(mx + 18, my + 274, "🗜  Download ZIP", 15, weight="bold")
    p.ring(mx + 8, my + 252, 166, 32)
    p.badge(mx + 230, my + 268, 2)
    p.cursor(mx + 158, my + 268, click=True)
    return p.save("05_github_zip.svg")


def bild_zip_entpacken():
    p = Pic(760, 400, "ZIP-Datei mit Alle extrahieren entpacken")
    rows = p.explorer(20, 16, 560, 250, "C:\\Users\\Name\\Downloads",
                      [("Full-Reax.-Test-Bibliothek-ESP32-main.zip", "ZIP-komprimierter Ordner"),
                       ("ESP32_GENERIC-....bin", "BIN-Datei")], sel=0)
    p.badge(14, rows[0] - 4, 1)
    p.rect(250, rows[0] + 12, 230, 140, fill="#f9f9f9", stroke="#b8c0c8", r=8)
    for i, s in enumerate(["Öffnen", "Alle extrahieren…", "An Start anheften", "Kopieren als Pfad"]):
        p.text(270, rows[0] + 40 + i * 30, s, 14, weight="bold" if i == 1 else "normal")
    p.ring(258, rows[0] + 52, 214, 28)
    p.badge(490, rows[0] + 66, 2)
    p.cursor(440, rows[0] + 66, click=True)
    p.note(500, 290, 250, ["1  ZIP-Datei mit der RECHTEN", "    Maustaste anklicken",
                           "2  „Alle extrahieren…“", "3  im nächsten Fenster", "    „Extrahieren“ klicken"])
    p.text(30, 392, "Unter Windows 10 steht „Alle extrahieren…“ weiter unten im Menü.", 12, "#555")
    return p.save("06_zip_entpacken.svg")


def bild_extrahieren_dialog():
    p = Pic(760, 360, "Dialog ZIP-komprimierte Ordner extrahieren")
    top = p.window(80, 16, 600, 320, "ZIP-komprimierte Ordner extrahieren")
    p.text(110, top + 40, "Wählen Sie ein Ziel aus, und extrahieren Sie die Dateien.", 16, weight="bold")
    p.text(110, top + 80, "Dateien werden in diesen Ordner extrahiert:", 14)
    p.rect(110, top + 92, 420, 28, fill="#fff", stroke="#8a8a8a", r=4)
    p.text(118, top + 111, "C:\\Users\\Name\\Downloads\\Full-Reax.-Test-Bibliothek-ESP32-main", 12)
    p.button(540, top + 92, 110, 28, "Durchsuchen…", size=13)
    p.checkbox(110, top + 156, "Dateien nach Extrahierung anzeigen", True)
    p.button(450, top + 240, 110, 32, "Extrahieren", primary=True)
    p.button(570, top + 240, 90, 32, "Abbrechen")
    p.badge(436, top + 256, 3)
    p.cursor(548, top + 258, click=True)
    return p.save("07_extrahieren.svg")


PROJEKT = [("docs", "Dateiordner"), ("examples", "Dateiordner"), ("lcdlib", "Dateiordner"),
           ("pc", "Dateiordner"), ("tests", "Dateiordner"), ("tools", "Dateiordner"),
           ("README.md", "MD-Datei")]


def bild_cmd_im_ordner():
    p = Pic(760, 400, "Eingabeaufforderung direkt im Projektordner öffnen")
    rows = p.explorer(20, 16, 720, 330, "C:\\Users\\Name\\Downloads\\Full-Reax...-main",
                      PROJEKT, address_text="cmd", focus=True)
    p.ring(100, 50, 470, 34)
    p.badge(586, 67, 1)
    p.cursor(250, 62, click=True)
    p.ring(36, rows[0] - 20, 120, rows[2] - rows[0] + 30)
    p.note(440, 160, 290, ["1  oben in die Adresszeile", "    klicken, alles markiert sich",
                           "2  cmd tippen (ersetzt den Pfad)", "3  Enter drücken",
                           "", "Richtiger Ordner? Man sieht", "lcdlib, examples, pc …"])
    return p.save("08_cmd_im_ordner.svg")


def bild_cmd_im_ordner_ergebnis():
    p = Pic(760, 300, "Eingabeaufforderung im Projektordner")
    p.cmd(20, 16, 720, 260, [
        "Microsoft Windows [Version 10.0.xxxxx]",
        "",
        "C:\\Users\\Name\\Downloads\\Full-Reax.-Test-Bibliothek-ESP32-main>dir",
        "02.12.2026  20:00    <DIR>          docs",
        "02.12.2026  20:00    <DIR>          examples",
        "02.12.2026  20:00    <DIR>          lcdlib",
        "02.12.2026  20:00    <DIR>          pc",
        "02.12.2026  20:00    <DIR>          tools",
        "",
        "C:\\Users\\Name\\Downloads\\Full-Reax.-Test-Bibliothek-ESP32-main>_",
    ])
    p.ring(26, 92, 590, 22)
    p.note(560, 110, 170, ["Hier steht der", "Projektordner –", "richtig!"], GREEN)
    return p.save("09_cmd_ergebnis.svg")


def bild_pip():
    p = Pic(760, 290, "Werkzeuge esptool und mpremote installieren")
    p.cmd(20, 16, 720, 250, [
        "C:\\...\\Full-Reax.-Test-Bibliothek-ESP32-main>python -m pip install esptool mpremote",
        "Collecting esptool",
        "  Downloading esptool-x.x.x.tar.gz (xxx kB)",
        "Collecting mpremote",
        "  ...",
        ("Successfully installed esptool-x.x.x mpremote-x.x.x pyserial-x.x ...", "#7ee787"),
        "",
        "C:\\...\\Full-Reax.-Test-Bibliothek-ESP32-main>_",
    ])
    p.note(470, 190, 260, ["„Successfully installed“ = fertig.", "Gelbe WARNING-Zeilen sind egal."], GREEN)
    return p.save("10_pip.svg")


GM_KATEGORIEN = ["Audio Processing Objects (APOs)", "Audio, Video und Gamecontroller",
                 "Audioeingänge und -ausgänge", "Bluetooth", "Computer", "Druckwarteschlangen",
                 "Eingabegeräte (Human Interface Devices)", "Firmware", "Grafikkarten",
                 "Laufwerke", "Mäuse und andere Zeigegeräte", "Monitore", "Netzwerkadapter"]


def geraete_manager(p, x, y, w, h, offen, rows=12):
    """Fenster wie der echte Geräte-Manager (Windows 11).
    offen: Liste (Kategorie, [Einträge]) – wird aufgeklappt eingefügt.
    Gibt {Text: y} der gezeichneten Zeilen zurück."""
    top = p.window(x, y, w, h, "Geräte-Manager")
    for i, m in enumerate(("Datei", "Aktion", "Ansicht", "?")):
        p.text(x + 12 + i * 66, top + 18, m, 13)
    p.line(x, top + 26, x + w, top + 26, "#e0e0e0")
    for i in range(6):                   # Symbolleiste (vereinfacht)
        p.rect(x + 12 + i * 30, top + 33, 20, 18, fill="#e8eef5", stroke="#9fb3c8", r=2)
    p.line(x, top + 58, x + w, top + 58, "#c8c8c8")
    yy = top + 80
    pos = {}
    p.text(x + 12, yy, "⌄  🖥  DESKTOP-PC", 14)
    yy += 26
    lines = []
    for name, items in offen:
        lines.append(("open", name))
        for it in items:
            lines.append(("item", it))
    rest = [k for k in GM_KATEGORIEN if k not in [n for n, _ in offen]]
    lines += [("closed", k) for k in rest]
    for kind, t in lines[:rows]:
        if kind == "item":
            p.text(x + 74, yy, t, 14)
        else:
            p.text(x + 32, yy, ("⌄  " if kind == "open" else "›  ") + t, 14,
                   weight="bold" if kind == "open" else "normal")
        pos[t] = yy
        yy += 26
    return pos


def warn(p, x, y):
    """Gelbes Warndreieck (Treiber fehlt)."""
    p.add('<path d="M{0} {1} l8 -14 l8 14 z" fill="#f4c20d" stroke="#7a5b00"/>'.format(x, y))
    p.text(x + 8, y - 2, "!", 11, "#000", "bold", "middle")


def bild_geraete_manager():
    p = Pic(820, 500, "Geräte-Manager über die Windows-Suche öffnen")
    sx, sy = taskbar(p, 440)
    # Suchfenster (geöffnet über das Suchfeld unten)
    p.rect(16, 20, 270, 400, fill="#f9f9f9", stroke="#b8c0c8", r=8)
    p.rect(30, 36, 242, 34, fill="#fff", stroke=BLUE, r=17, sw=2)
    p.text(46, 59, "🔍  Geräte-Manager", 15)
    p.text(30, 100, "Höchste Übereinstimmung", 13, "#555", "bold")
    p.rect(30, 112, 242, 64, fill="#e5eef8", stroke="#c3d7ec", r=6)
    p.rect(44, 128, 30, 30, fill="#fff", stroke="#888", r=3)
    p.text(59, 150, "🖥", 16, anchor="middle")
    p.text(86, 141, "Geräte-Manager", 15, weight="bold")
    p.text(86, 162, "Systemsteuerung", 13, "#555")
    p.ring(34, 116, 234, 56)
    p.badge(sx + 198, sy, 1)
    p.cursor(sx + 120, sy - 4)
    p.badge(282, 53, 2)
    p.badge(282, 144, 3)
    p.cursor(222, 146, click=True)
    p.note(30, 330, 242, ["1  unten ins Suchfeld klicken", "2  Geräte-Manager tippen",
                          "3  Geräte-Manager anklicken"])
    pos = geraete_manager(p, 300, 16, 506, 404,
                          [("Anschlüsse (COM & LPT)",
                            ["🔌 Silicon Labs CP210x USB to UART Bridge (COM3)"])], rows=8)
    ya = pos["Anschlüsse (COM & LPT)"]
    p.badge(560, ya - 5, 4)
    yc = pos["🔌 Silicon Labs CP210x USB to UART Bridge (COM3)"]
    p.ring(364, yc - 19, 434, 27)
    p.badge(790, yc + 14, 5)
    p.note(530, 326, 236, ["4  Anschlüsse aufklappen",
                           "5  Zahl hinter COM merken",
                           "    hier: COM3"])
    return p.save("11_geraete_manager.svg")


def bild_treiber_fehlt():
    p = Pic(820, 470, "Treiber fehlt: ESP32 unter „Andere Geräte“")
    pos = geraete_manager(p, 16, 16, 470, 440,
                          [("Andere Geräte", ["    Bluetooth-Peripheriegerät",
                                              "    CP2102 USB to UART Bridge Controller"])],
                          rows=11)
    yc = pos["    CP2102 USB to UART Bridge Controller"]
    warn(p, 74, yc + 1)
    p.ring(66, yc - 19, 360, 27)
    p.badge(440, yc - 5, 1)
    p.cursor(395, yc - 6, click=True)
    # Kontextmenü (Rechtsklick)
    mx, my = 300, yc + 14
    p.rect(mx, my, 260, 146, fill="#fff", stroke="#b8c0c8", r=6)
    for i, t in enumerate(["Treiber aktualisieren", "Gerät deaktivieren", "Gerät deinstallieren",
                           "Nach geänderter Hardware suchen", "Eigenschaften"]):
        p.text(mx + 14, my + 26 + i * 27, t, 14, weight="bold" if i == 0 else "normal")
    p.ring(mx + 6, my + 8, 200, 26)
    p.badge(mx + 222, my + 21, 2)
    p.note(574, 40, 232, ["Gelbes Dreieck + „Andere", "Geräte“ = Treiber fehlt.",
                          "Thonny findet den ESP32", "so NICHT.", "",
                          "1  Rechtsklick auf CP2102 …", "2  Treiber aktualisieren",
                          "    (weiter: siehe Text)"])
    p.note(574, 330, 232, ["Danach steht der ESP32 unter", "„Anschlüsse (COM & LPT)“",
                           "mit COM-Nummer."], color="#1f883d")
    return p.save("11b_treiber_fehlt.svg")


def bild_micropython_download():
    p = Pic(760, 400, "MicroPython-Firmware für ESP32 herunterladen")
    top = p.browser(20, 16, 720, 360, "micropython.org/download/ESP32_GENERIC/")
    p.text(44, top + 34, "ESP32 / WROOM", 22, weight="bold")
    p.text(44, top + 64, "Vendor: Espressif", 13, "#555")
    p.text(44, top + 110, "Firmware", 18, weight="bold")
    p.text(44, top + 140, "Releases", 15, weight="bold")
    p.text(60, top + 170, "v1.xx.x (20xx-xx-xx)", 13)
    p.text(214, top + 170, ".bin", 14, BLUE, "bold")
    p.text(260, top + 170, "[.app-bin] [.elf] [.map] [Release notes] (latest)", 13)
    p.ring(206, top + 152, 46, 26)
    p.badge(230, top + 138, 1)
    p.cursor(240, top + 170, click=True)
    p.text(60, top + 196, "v1.xx.x (20xx-xx-xx) .bin [.app-bin] ...", 13, "#555")
    p.note(300, top + 220, 410, ["Oberste Zeile (latest) → nur „.bin“ anklicken.",
                                 "Die Datei aus „Downloads“ in den Projektordner ziehen",
                                 "(dort, wo lcdlib, examples, pc liegen)."])
    return p.save("12_micropython_download.svg")


def bild_esp32_boot():
    p = Pic(760, 330, "ESP32-Board mit BOOT-Taste")
    p.rect(150, 70, 460, 180, fill="#1b4f72", stroke="#0e2f45", r=10, sw=2)
    for i in range(19):
        p.add('<circle cx="{}" cy="82" r="4" fill="#d4ac0d"/>'.format(180 + i * 22))
        p.add('<circle cx="{}" cy="238" r="4" fill="#d4ac0d"/>'.format(180 + i * 22))
    p.rect(340, 115, 150, 95, fill="#b2babb", stroke="#7f8c8d", r=4)
    p.text(415, 168, "ESP32", 16, "#2c3e50", "bold", "middle")
    p.rect(118, 135, 48, 50, fill="#bdc3c7", stroke="#7f8c8d", r=3)
    p.text(80, 166, "USB", 14, "#1b1b1b", "bold", "middle")
    p.rect(200, 110, 34, 28, fill="#ecf0f1", stroke="#7f8c8d", r=3)
    p.add('<circle cx="217" cy="124" r="8" fill="#2c3e50"/>')
    p.text(217, 158, "EN", 13, "#fff", "bold", "middle")
    p.rect(200, 180, 34, 28, fill="#ecf0f1", stroke="#7f8c8d", r=3)
    p.add('<circle cx="217" cy="194" r="8" fill="#2c3e50"/>')
    p.text(217, 228, "BOOT", 13, "#fff", "bold", "middle")
    p.ring(192, 172, 50, 44)
    p.arrow(120, 290, 196, 214)
    p.note(260, 268, 480, ["Bleibt das Flashen bei „Connecting….“ stehen: BOOT gedrückt",
                           "halten, bis Prozentzahlen erscheinen, dann loslassen."])
    p.text(250, 50, "EN = Neustart (Reset)    BOOT = Flash-Modus", 14, "#1b1b1b", "bold")
    return p.save("13_esp32_boot.svg")


def bild_flashen():
    p = Pic(760, 330, "MicroPython mit esptool auf den ESP32 schreiben")
    p.cmd(20, 16, 720, 290, [
        "C:\\...-main>python -m esptool --chip esp32 --port COM3 erase_flash",
        "Connecting....",
        "Chip is ESP32-D0WD-V3 (revision v3.1)",
        ("Chip erase completed successfully in 6.3s", "#7ee787"),
        "",
        "C:\\...-main>python -m esptool --chip esp32 --port COM3 --baud 460800",
        "             write_flash -z 0x1000 ESP32_GENERIC-20xxxxxx-v1.xx.x.bin",
        "Writing at 0x0019b2c1... (100 %)",
        ("Hash of data verified.", "#7ee787"),
        "Hard resetting via RTS pin...",
    ])
    p.note(470, 236, 260, ["Befehl in EINER Zeile eintippen", "(hier nur umgebrochen)"])
    return p.save("14_flashen.svg")


def bild_install_bat():
    p = Pic(760, 470, "lcdlib mit Doppelklick auf install_windows.bat installieren")
    rows = p.explorer(20, 16, 420, 230, "...\\Full-Reax...-main\\tools",
                      [("anleitung_bilder.py", "PY-Datei"), ("build_mpy.py", "PY-Datei"),
                       ("install_windows.bat", "Windows-Batchdatei"),
                       ("simulator.py", "PY-Datei")], sel=2)
    p.ring(28, rows[2] - 21, 404, 30)
    p.badge(30, rows[2] - 26, 1)
    p.cursor(215, rows[2] - 4, click=True)
    p.text(40, rows[2] + 76, "Doppelklick", 14, RED, "bold")
    p.cmd(250, 200, 490, 240, [
        "[1/3] mpremote installieren/aktualisieren ...",
        "[2/3] Kompilieren uebersprungen",
        "[3/3] Kopiere lcdlib auf den ESP32 ...",
        "cp lcdlib :",
        ("lcdlib 1.x.x installiert", "#7ee787"),
        "",
        ("Fertig! Test:  python -m mpremote run", "#7ee787"),
        ("       examples\\einfach\\01_hallo_welt.py", "#7ee787"),
        "Drücken Sie eine beliebige Taste . . .",
    ], title="install_windows.bat")
    return p.save("15_install_bat.svg")


def bild_lcd():
    p = Pic(760, 300, "LCD zeigt LCD FUNKTIONIERT")
    p.rect(110, 40, 540, 200, fill="#1e8449", stroke="#145a32", r=10, sw=2)
    p.rect(140, 70, 480, 140, fill="#2e86c1", stroke="#1b4f72", r=4, sw=2)
    lines = ["LCD FUNKTIONIERT", "Grüße aus München!", "", ""]
    for i, s in enumerate(lines):
        p.text(156, 108 + i * 30, s.ljust(20), 24, "#ffffff", "bold", font=MONO)
    for i in range(4):
        p.add('<circle cx="{}" cy="56" r="5" fill="#d4ac0d"/>'.format(130 + i * 14))
    p.text(380, 275, "So sieht ein 20×4-LCD nach examples\\einfach\\01_hallo_welt.py aus", 14, anchor="middle")
    return p.save("16_lcd_hallo.svg")


def bild_editor():
    p = Pic(760, 400, "main.py im Windows-Editor bearbeiten")
    p.cmd(20, 16, 720, 90, [
        "C:\\...-main>copy examples\\einfach\\04_menue.py main.py",
        "C:\\...-main>notepad main.py",
    ])
    top = p.window(60, 120, 640, 260, "main.py – Editor")
    p.text(76, top + 22, "Datei   Bearbeiten   Anzeigen", 13, "#444")
    p.line(60, top + 32, 700, top + 32, "#e0e0e0")
    code = ["import lcdlib", "", "lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)",
            "lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)", "...", ]
    for i, s in enumerate(code):
        p.text(76, top + 56 + i * 22, s, 14, font=MONO)
    p.ring(70, top + 82, 560, 52)
    p.note(330, top + 170, 360, ["Pins und Adresse an die eigene Verkabelung",
                                 "anpassen, dann Strg + S (Speichern)."])
    return p.save("17_editor.svg")


def bild_empfaenger():
    p = Pic(760, 300, "WLAN-Empfänger am PC starten")
    p.cmd(20, 16, 720, 270, [
        "C:\\...-main>cd pc",
        "",
        "C:\\...-main\\pc>python receiver.py",
        "Empfänger läuft. Port 5000  Datei: C:\\...\\pc\\messdaten.csv",
        ("Im ESP32-Programm verwenden:  ip=\"192.168.178.50\", port=5000", "#f9e2af"),
        "Warte auf Daten ... (Beenden mit Strg+C)",
        "192.168.178.77  02.12.2026 | 14:05:10 | 24,7 | 42",
        "192.168.178.77  02.12.2026 | 14:05:20 | 24,6 | 43",
    ])
    p.ring(26, 131, 560, 22)
    p.note(470, 200, 260, ["Diese Zeile ins ESP32-Programm", "übernehmen (eigene IP!)"])
    return p.save("18_empfaenger.svg")


def bild_firewall():
    p = Pic(760, 380, "Windows-Firewall: Zugriff zulassen")
    top = p.window(80, 16, 600, 340, "Windows-Sicherheit")
    p.text(110, top + 40, "Die Windows Defender Firewall hat einige Features", 17, weight="bold")
    p.text(110, top + 64, "dieser App blockiert.", 17, weight="bold")
    p.text(110, top + 100, "Name:        Python", 14)
    p.text(110, top + 140, "Python Kommunikation in diesen Netzwerken zulassen:", 14)
    p.checkbox(130, top + 172, "Private Netzwerke, z. B. Heim- oder Arbeitsplatznetzwerk", True)
    p.checkbox(130, top + 202, "Öffentliche Netzwerke, z. B. in Flughäfen und Cafés", False)
    p.ring(122, top + 152, 470, 30)
    p.badge(608, top + 167, 1)
    p.button(380, top + 262, 150, 32, "Zugriff zulassen", primary=True)
    p.button(540, top + 262, 110, 32, "Abbrechen")
    p.badge(366, top + 278, 2)
    p.cursor(522, top + 280, click=True)
    return p.save("19_firewall.svg")


def bild_excel():
    p = Pic(760, 300, "messdaten.csv in Excel")
    top = p.window(20, 16, 720, 260, "messdaten.csv – Excel")
    cols = ["", "A", "B", "C", "D", "E"]
    widths = [40, 120, 100, 130, 170, 110]
    rows = [["1", "Datum", "Uhrzeit", "Temperatur", "Luftfeuchtigkeit", "Spannung"],
            ["2", "02.12.2026", "14:05:10", "24,7", "42", "4,13"],
            ["3", "02.12.2026", "14:05:20", "21,3", "57", "4"],
            ["4", "02.12.2026", "14:05:30", "24,6", "51", "3,99"]]
    y = top + 20
    for r, row in enumerate([cols] + rows):
        x = 30
        for c, cell in enumerate(row):
            head = r == 0 or c == 0
            p.rect(x, y, widths[c], 28, fill="#f3f3f3" if head else "#fff", stroke="#d0d0d0", r=0)
            right = r > 1 and c >= 3
            p.text(x + (widths[c] - 8 if right else 8), y + 19, cell, 13,
                   weight="bold" if r == 1 and c else "normal", anchor="end" if right else "start")
            x += widths[c]
        y += 28
    p.note(40, top + 180, 640, ["Doppelklick auf messdaten.csv genügt: Trennzeichen „;“ und Dezimalkomma",
                                "passen zu deutschem Excel. Zahlen stehen rechtsbündig = Excel rechnet damit."], GREEN)
    return p.save("20_excel.svg")


THONNY_MENU = ["Datei", "Bearbeiten", "Ansicht", "Ausführen", "Werkzeuge", "Hilfe"]


def thonny(p, x, y, w, h, title="Thonny", files=None, device=None, editor=None, tab=None,
           shell=None, status="MicroPython (ESP32)  •  CP2102 USB to UART Bridge Controller @ COM3",
           folder="...\\Full-Reax.-Test-Bibliothek-ESP32-main"):
    """Thonny-Hauptfenster. Gibt Koordinaten wichtiger Stellen zurück."""
    pos = {}
    top = p.window(x, y, w, h, title)
    mx = x + 12
    for m in THONNY_MENU:
        pos["menu_" + m] = (mx, top + 18)
        p.text(mx, top + 18, m, 13)
        mx += len(m) * 7.6 + 16
    tb = top + 26
    p.line(x, tb, x + w, tb, "#e0e0e0")
    icons = [("📄", "#555"), ("📂", "#555"), ("💾", "#555"), ("▶", "#2e9e44"), ("🐞", "#555"),
             ("⤼", "#555"), ("⤵", "#555"), ("⤴", "#555"), ("⏵⏵", "#555"), ("■", "#d62828")]
    ix = x + 14
    for sym, col in icons:
        if sym == "▶":
            p.add('<circle cx="{}" cy="{}" r="13" fill="#2e9e44"/>'.format(ix + 10, tb + 20))
            p.text(ix + 11, tb + 26, "▶", 15, "#fff", anchor="middle")
            pos["run"] = (ix + 10, tb + 20)
        elif sym == "■":
            p.add('<polygon points="{}" fill="#d62828"/>'.format(" ".join(
                "{},{}".format(ix + 10 + 13 * c, tb + 20 + 13 * s_) for c, s_ in
                ((-0.38, -0.92), (0.38, -0.92), (0.92, -0.38), (0.92, 0.38), (0.38, 0.92),
                 (-0.38, 0.92), (-0.92, 0.38), (-0.92, -0.38)))))
            p.text(ix + 10, tb + 24, "STOP", 6, "#fff", "bold", "middle")
            pos["stop"] = (ix + 10, tb + 20)
        else:
            p.text(ix + 10, tb + 26, sym, 15, col, anchor="middle")
        ix += 34
    body = tb + 40
    p.line(x, body, x + w, body, "#e0e0e0")
    left = x
    if files is not None or device is not None:
        fw = 250
        p.line(x + fw, body, x + fw, y + h - 24, "#d0d0d0")
        p.text(x + 10, body + 18, "Dateien", 12, "#555", "bold")
        yy = body + 40
        p.text(x + 10, yy, "Dieser Computer", 12, BLUE, "bold")
        p.text(x + 10, yy + 18, folder, 11, "#555")
        yy += 42
        for i, name in enumerate(files or []):
            folder = "." not in name
            p.text(x + 18, yy, ("📁 " if folder else "📄 ") + name, 13)
            pos["file_" + name] = (x + 18, yy)
            yy += 22
        if device is not None:
            yy += 8
            p.line(x, yy - 12, x + fw, yy - 12, "#d0d0d0")
            p.text(x + 10, yy + 6, "MicroPython device", 12, BLUE, "bold")
            pos["device"] = (x + 10, yy + 6)
            yy += 30
            for name in device:
                folder = "." not in name
                p.text(x + 18, yy, ("📁 " if folder else "📄 ") + name, 13)
                pos["dev_" + name] = (x + 18, yy)
                yy += 22
        left = x + fw
    sh_top = y + h - 24 - (len(shell or []) * 18 + 40 if shell is not None else 0)
    if editor is not None:
        p.rect(left + 8, body + 6, 150, 24, fill="#fff", stroke="#d0d0d0", r=3)
        p.text(left + 16, body + 23, tab or "<unbenannt>", 12)
        yy = body + 52
        for i, ln in enumerate(editor):
            p.text(left + 12, yy, str(i + 1).rjust(2), 12, "#999", font=MONO)
            p.text(left + 40, yy, ln, 13, font=MONO)
            yy += 20
    if shell is not None:
        p.line(left, sh_top, x + w, sh_top, "#d0d0d0")
        p.text(left + 10, sh_top + 18, "Kommandozeile", 12, "#555", "bold")
        pos["shell"] = (left + 10, sh_top + 18)
        yy = sh_top + 38
        for ln in shell:
            col = "#1b1b1b"
            if isinstance(ln, tuple):
                ln, col = ln
            p.text(left + 12, yy, ln, 12, col, font=MONO)
            yy += 18
    p.rect(x + 1, y + h - 24, w - 2, 23, fill="#f3f3f3", stroke="#f3f3f3", r=0)
    p.text(x + w - 12, y + h - 8, status, 12, "#333", anchor="end")
    pos["status"] = (x + w - 12, y + h - 8)
    return pos


def bild_thonny_download():
    p = Pic(760, 380, "Thonny auf thonny.org herunterladen")
    top = p.browser(20, 16, 720, 350, "thonny.org")
    p.text(44, top + 40, "Thonny", 30, weight="bold")
    p.text(44, top + 68, "Python IDE for beginners", 15, "#555")
    p.rect(420, top + 20, 290, 90, fill="#fffbe6", stroke="#e0c068", r=6)
    p.text(436, top + 46, "Download version 4.x.x for", 15, weight="bold")
    p.text(436, top + 76, "Windows", 16, BLUE, "bold")
    p.text(510, top + 76, "•  Mac  •  Linux", 15, "#555")
    p.ring(428, top + 56, 80, 28)
    p.badge(420, top + 56, 1)
    p.rect(360, top + 126, 350, 104, fill="#fff", stroke="#b8c0c8", r=6)
    p.text(376, top + 154, "Installer with 64-bit Python 3.x,", 14, BLUE)
    p.text(376, top + 174, "requires 64-bit Windows 8.1 / 10 / 11", 13, "#555")
    p.text(376, top + 214, "Portable variant with 64-bit Python ...", 13, "#999")
    p.ring(368, top + 136, 320, 46)
    p.badge(700, top + 136, 2)
    p.cursor(664, top + 160, click=True)
    p.note(44, top + 150, 290, ["1  Maus auf „Windows“", "2  den Installer anklicken",
                                "    (Datei thonny-4.x.x.exe)"])
    return p.save("30_thonny_download.svg")


def bild_thonny_erststart():
    p = Pic(760, 330, "Thonny beim ersten Start: Sprache wählen")
    top = p.window(170, 16, 420, 290, "Thonny")
    p.text(380, top + 40, "Welcome to Thonny!", 20, weight="bold", anchor="middle")
    p.text(200, top + 92, "Language:", 14)
    p.rect(330, top + 74, 230, 28, fill="#fff", stroke="#8a8a8a", r=4)
    p.text(340, top + 93, "Deutsch [BETA]", 14)
    p.text(546, top + 93, "▾", 14, anchor="middle")
    p.ring(324, top + 68, 242, 40)
    p.badge(578, top + 88, 1)
    p.text(200, top + 142, "Initial settings:", 14)
    p.rect(330, top + 124, 230, 28, fill="#fff", stroke="#8a8a8a", r=4)
    p.text(340, top + 143, "Standard", 14)
    p.text(546, top + 143, "▾", 14, anchor="middle")
    p.button(310, top + 196, 140, 36, "Let's go!", primary=True)
    p.badge(296, top + 214, 2)
    p.cursor(430, top + 216, click=True)
    p.note(600, 120, 150, ["1  Deutsch", "2  Let's go!"])
    return p.save("31_thonny_erststart.svg")


def bild_thonny_menue():
    p = Pic(760, 400, "Thonny: Werkzeuge, Optionen öffnen")
    pos = thonny(p, 20, 16, 720, 360, editor=["", ""], shell=[(">>>", "#1b1b1b")],
                 status="Lokales Python 3 • ...\\python.exe")
    mx, my = pos["menu_Werkzeuge"]
    p.ring(mx - 6, my - 16, 82, 22)
    p.badge(mx + 38, my - 30, 1)
    p.rect(mx - 4, my + 8, 250, 150, fill="#f9f9f9", stroke="#b8c0c8", r=4)
    items = ["System Terminal öffnen ...", "Verwalte Pakete ...",
             "Verwalte Plug-ins ...", "Optionen..."]
    for i, s_ in enumerate(items):
        p.text(mx + 10, my + 36 + i * 32, s_, 14, weight="bold" if i == 3 else "normal")
    p.ring(mx, my + 112, 240, 30)
    p.badge(mx + 258, my + 128, 2)
    p.cursor(mx + 120, my + 128, click=True)
    p.note(480, 250, 240, ["Abkürzung: unten rechts", "auf den Interpreter-Namen", "klicken (siehe roter Rahmen)"])
    sx, sy = pos["status"]
    sw = len("Lokales Python 3 • ...\\python.exe") * 6.9 + 16
    p.ring(sx - sw + 6, sy - 17, sw, 24)
    return p.save("32_thonny_menue.svg")


def bild_thonny():
    p = Pic(760, 400, "Thonny: Interpreter MicroPython ESP32 wählen")
    top = p.window(80, 16, 600, 360, "Thonny Extras")
    for i, s in enumerate(["Allgemein", "Interpreter", "Editor", "Kommandozeile"]):
        p.text(110 + i * 110, top + 30, s, 14, BLUE if i == 1 else "#444",
               "bold" if i == 1 else "normal")
    p.line(80, top + 42, 680, top + 42, "#d0d0d0")
    p.text(110, top + 72, "Welche Art von Interpreter soll Thonny zur Ausführung", 14)
    p.text(110, top + 90, "Deines Codes benutzen?", 14)
    p.rect(110, top + 100, 460, 30, fill="#fff", stroke="#8a8a8a", r=4)
    p.text(120, top + 120, "MicroPython (ESP32)", 14)
    p.text(552, top + 120, "▾", 14)
    p.badge(590, top + 115, 1)
    p.text(110, top + 162, "Port oder WebREPL", 14)
    p.rect(110, top + 172, 460, 30, fill="#fff", stroke="#8a8a8a", r=4)
    p.text(120, top + 192, "CP2102 USB to UART Bridge Controller (COM3)", 14)
    p.badge(590, top + 187, 2)
    p.text(110, top + 240, "MicroPython installieren oder aktualisieren (esptool)", 13, BLUE)
    p.text(110, top + 262, "(nur beim ersten Mal nötig – siehe nächster Schritt)", 12, "#777")
    p.button(470, top + 290, 90, 32, "OK", primary=True)
    p.button(570, top + 290, 90, 32, "Abbrechen")
    p.badge(456, top + 306, 3)
    p.cursor(542, top + 308, click=True)
    return p.save("21_thonny.svg")


def bild_thonny_esptool():
    p = Pic(760, 420, "Thonny: MicroPython auf den ESP32 installieren")
    top = p.window(110, 16, 540, 390, "Install MicroPython (esptool)")
    fields = [("Target port", "CP2102 USB to UART Bridge Controller (COM3)"),
              ("MicroPython family", "ESP32"),
              ("variant", "Espressif • ESP32 / WROOM"),
              ("version", "1.xx.x")]
    for i, (lab, val) in enumerate(fields):
        yy = top + 44 + i * 56
        p.text(140, yy, lab, 14)
        p.rect(140, yy + 8, 420, 28, fill="#fff", stroke="#8a8a8a", r=4)
        p.text(150, yy + 27, val, 14)
        p.text(546, yy + 27, "▾", 14, anchor="middle")
        p.badge(584, yy + 22, i + 1)
    p.text(140, top + 286, "☰", 18, "#555")
    p.button(440, top + 318, 120, 34, "Install", primary=True)
    p.badge(426, top + 335, 5)
    p.cursor(552, top + 342, click=True)
    p.note(126, top + 300, 280, ["Warten bis „Done!“ erscheint,", "dann „Close“."], GREEN)
    return p.save("33_thonny_esptool.svg")


def bild_thonny_verbunden():
    p = Pic(760, 360, "Thonny ist mit dem ESP32 verbunden")
    pos = thonny(p, 20, 16, 720, 320, editor=[""], shell=[
        "MicroPython v1.xx.x on 20xx-xx-xx; Generic ESP32 module with ESP32",
        "Type \"help()\" for more information.",
        ">>> print(\"Hallo\")",
        ("Hallo", GREEN),
        ">>> "])
    sx, sy = pos["status"]
    p.ring(sx - 432, sy - 17, 438, 24)
    p.note(380, 90, 340, ["So sieht es richtig aus:", "unten „MicroPython v1…“ und „>>>“,",
                          "unten rechts MicroPython (ESP32) … @ COM3."], GREEN)
    return p.save("34_thonny_verbunden.svg")


PROJEKT_THONNY = ["docs", "examples", "lcdlib", "pc", "tools", "README.md"]


THONNY_ANSICHT = ["Assistent", "Ausnahme", "Dateien", "Gliederung", "Heap", "Hilfe",
                  "✔ Kommandozeile", "Notizen", "Objektinspektor", "Programmbaum", "Stack",
                  "ToDo", "Variablen", None, "Programm-Argumente", "Drucken", None,
                  "Schrift vergrößern|Ctrl++", "Schrift verkleinern|Ctrl+-", None,
                  "Den Cursor im Editor aktivieren|Alt+E", "Den Cursor der Shell aktivieren|Alt+S"]


def bild_thonny_ansicht():
    p = Pic(760, 640, "Thonny: Menü Ansicht → Dateien")
    pos = thonny(p, 20, 16, 720, 610, editor=[""], shell=[">>> "])
    mx, my = pos["menu_Ansicht"]
    p.ring(mx - 6, my - 16, 66, 22)
    p.badge(mx + 26, my - 30, 1)
    x0, y0 = mx - 8, my + 8
    p.rect(x0, y0, 390, 22 + 24 * len(THONNY_ANSICHT) - 40, fill="#f9f9f9", stroke="#b8c0c8", r=2)
    yy = y0 + 22
    for item in THONNY_ANSICHT:
        if item is None:
            p.line(x0 + 4, yy - 8, x0 + 386, yy - 8, "#c8c8c8")
            yy += 10
            continue
        label, _, key = item.partition("|")
        if label.startswith("✔ "):
            p.text(x0 + 12, yy, "✔", 13)
            label = label[2:]
        p.text(x0 + 32, yy, label, 14, weight="bold" if label == "Dateien" else "normal")
        if key:
            p.text(x0 + 380, yy, key, 13, anchor="end")
        if label == "Dateien":
            p.ring(x0 + 4, yy - 17, 180, 24)
            p.badge(x0 + 198, yy - 5, 2)
            p.cursor(x0 + 120, yy - 6, click=True)
        yy += 24
    p.note(430, 250, 300, ["1  oben auf „Ansicht“ klicken",
                           "2  „Dateien“ anklicken (3. Zeile)",
                           "",
                           "Den Haken bei „Kommandozeile“",
                           "nicht wegklicken."])
    return p.save("35a_thonny_ansicht.svg")


def bild_thonny_upload():
    p = Pic(760, 480, "Thonny: Ordner lcdlib auf den ESP32 hochladen")
    pos = thonny(p, 20, 16, 720, 450, files=PROJEKT_THONNY, device=["boot.py"],
                 editor=[], shell=[">>> "])
    mx, my = pos["menu_Ansicht"]
    p.ring(mx - 6, my - 16, 66, 22)
    p.badge(mx + 26, my - 30, 1)
    fx, fy = pos["file_lcdlib"]
    p.rect(fx - 8, fy - 16, 230, 22, fill="#cce4f7", stroke="#99c9ef", r=3)
    p.text(fx, fy, "📁 lcdlib", 13)
    p.badge(fx - 8, fy - 5, 2)
    p.rect(fx + 110, fy + 6, 250, 132, fill="#f9f9f9", stroke="#b8c0c8", r=4)
    for i, s_ in enumerate(["Upload nach /", "Im Systemdateimanager öffnen", "Neue Datei", "Löschen"]):
        p.text(fx + 124, fy + 32 + i * 30, s_, 14, weight="bold" if i == 0 else "normal")
    p.ring(fx + 116, fy + 14, 238, 26)
    p.badge(fx + 372, fy + 27, 3)
    p.cursor(fx + 300, fy + 28, click=True)
    p.note(440, 316, 290, ["1  Ansicht → Dateien einblenden",
                           "2  NUR lcdlib mit RECHTER Maustaste",
                           "    (nicht den ganzen Projektordner!)",
                           "3  „Upload nach /“ (dauert ca. 1 Min.)"])
    return p.save("35_thonny_upload.svg")


def bild_thonny_upload_fertig():
    p = Pic(760, 300, "Thonny: lcdlib liegt auf dem ESP32")
    p.rect(20, 16, 300, 260, fill="#fff", stroke="#6b7785", r=8)
    p.text(32, 42, "MicroPython device", 13, BLUE, "bold")
    for i, s_ in enumerate(["📁 lcdlib", "📄 boot.py"]):
        p.text(42, 76 + i * 26, s_, 14)
    p.ring(34, 58, 140, 26)
    p.note(350, 60, 380, ["Geklappt, wenn unter „MicroPython device“",
                          "der Ordner lcdlib erscheint.",
                          "",
                          "Doppelklick auf lcdlib zeigt die Dateien",
                          "auf dem ESP32 (z. B. __init__.py, core, menus …)."], GREEN)
    return p.save("36_thonny_upload_fertig.svg")


def bild_thonny_starten():
    p = Pic(760, 460, "Thonny: Beispiel öffnen und starten")
    pos = thonny(p, 20, 16, 720, 430, files=["00_i2c_scanner.py", "01_hallo_welt.py",
                                             "02_lcd_befehle.py", "04_menue.py"],
                 editor=["# 01 – Der erste Test: LCD funktioniert?", "import lcdlib", "",
                         "lcdlib.init(cols=20, rows=4, address=0x27,",
                         "            sda=21, scl=22)",
                         "lcdlib.print_at(0, 0, \"LCD FUNKTIONIERT\")"],
                 tab="01_hallo_welt.py", folder="...\\Full-Reax...-main\\examples\\einfach", shell=[">>> %Run -c $EDITOR_CONTENT", ">>> "])
    fx, fy = pos["file_01_hallo_welt.py"]
    p.badge(fx - 8, fy - 5, 1)
    p.text(fx + 150, fy, "Doppelklick", 12, RED, "bold")
    rx, ry = pos["run"]
    p.badge(rx, ry + 34, 2)
    p.cursor(rx + 8, ry + 8, click=True)
    sx, sy = pos["stop"]
    p.badge(sx + 32, sy, 3)
    p.note(480, 330, 250, ["1  Beispiel doppelt anklicken", "2  ▶ (oder F5) = starten",
                           "3  ■ = stoppen"])
    return p.save("37_thonny_starten.svg")


def bild_thonny_examples():
    p = Pic(760, 440, "Thonny: Ordner examples öffnen")
    pos = thonny(p, 20, 16, 720, 410, files=PROJEKT_THONNY, device=["boot.py", "lcdlib"],
                 editor=[], shell=[">>> "])
    fx, fy = pos["file_examples"]
    p.rect(fx - 8, fy - 16, 230, 22, fill="#cce4f7", stroke="#99c9ef", r=3)
    p.text(fx, fy, "📁 examples", 13)
    p.badge(fx - 8, fy - 5, 1)
    p.cursor(fx + 70, fy - 6, click=True)
    p.text(fx + 120, fy, "Doppelklick", 12, RED, "bold")
    dx, dy = pos["device"]
    p.ring(dx - 4, dy - 16, 236, 66)
    p.note(420, 150, 310, ["Links oben bei „Dieser Computer“ steht",
                           "der Projektordner (wie in Schritt 12).",
                           "",
                           "1  examples doppelt anklicken,",
                           "   danach einfach doppelt anklicken",
                           "",
                           "Unten bei „MicroPython device“ sollen",
                           "boot.py und lcdlib stehen (Schritt 12)."])
    return p.save("37b_thonny_examples.svg")


def bild_thonny_scanner_start():
    p = Pic(760, 500, "Thonny: I2C-Scanner starten und Adresse ablesen")
    shell = [">>> %Run -c $EDITOR_CONTENT", "I2C-Geräte gefunden:", "",
             ("0x27   PCF8574 (LCD-Adapter, Standard)", GREEN), ">>> "]
    pos = thonny(p, 20, 16, 720, 470,
                 files=["00_i2c_scanner.py", "01_hallo_welt.py", "02_lcd_befehle.py",
                        "03_tasten.py", "04_menue.py", "06_zahlen.py"],
                 editor=["# 00 – I²C-Scanner", "import lcdlib", "",
                         "lcdlib.scan_i2c(sda=21, scl=22)"],
                 tab="00_i2c_scanner.py", folder="...\\...-main\\examples\\einfach", shell=shell)
    fx, fy = pos["file_00_i2c_scanner.py"]
    p.rect(fx - 8, fy - 16, 230, 22, fill="#cce4f7", stroke="#99c9ef", r=3)
    p.text(fx, fy, "📄 00_i2c_scanner.py", 13)
    p.badge(fx - 8, fy - 5, 2)
    p.text(fx + 160, fy, "Doppelklick", 10, RED, "bold")
    rx, ry = pos["run"]
    p.badge(rx, ry + 34, 3)
    p.cursor(rx + 8, ry + 8, click=True)
    sx, sy = pos["shell"]
    y27 = sy + 20 + 3 * 18
    p.ring(sx - 2, y27 - 15, 320, 22)
    p.badge(sx + 330, y27 - 4, 4)
    p.note(286, 238, 444, ["2  00_i2c_scanner.py doppelt anklicken (öffnet sich in der Mitte)",
                           "3  grüner Knopf ▶ oben (oder F5) – startet den Scanner",
                           "4  unten die Adresse ablesen: hier 0x27"])
    return p.save("37c_thonny_scanner.svg")


def bild_thonny_scanner():
    p = Pic(760, 300, "Thonny: Ausgabe des I2C-Scanners und Fehlermeldung")
    p.rect(20, 16, 720, 120, fill="#fff", stroke="#6b7785", r=8)
    p.text(32, 40, "Kommandozeile – 00_i2c_scanner.py", 12, "#555", "bold")
    for i, s_ in enumerate([">>> %Run -c $EDITOR_CONTENT", "I2C-Geräte gefunden:", "",
                            "0x27   PCF8574 (LCD-Adapter, Standard)"]):
        p.text(32, 62 + i * 18, s_, 13, GREEN if i == 3 else "#1b1b1b", font=MONO)
    p.rect(20, 150, 720, 126, fill="#fff", stroke="#6b7785", r=8)
    p.text(32, 174, "Kommandozeile – falsche Adresse im Programm", 12, "#555", "bold")
    for i, s_ in enumerate(["Traceback (most recent call last):", "  ...",
                            "LCDError: LCD ERROR: Adresse 0x27 nicht gefunden.",
                            "Gefunden: 0x3F", "Tipp: lcdlib.scan_i2c()"]):
        p.text(32, 196 + i * 18, s_, 13, RED if i >= 2 else "#1b1b1b", font=MONO)
    p.note(470, 190, 260, ["In init() address=0x3F", "eintragen und neu starten."])
    return p.save("38_thonny_meldungen.svg")


def bild_thonny_speichern():
    p = Pic(760, 360, "Thonny: Programm als main.py auf dem ESP32 speichern")
    top = p.window(20, 16, 340, 200, "Wohin soll gespeichert werden?")
    p.button(50, top + 40, 280, 40, "Dieser Computer")
    p.button(50, top + 100, 280, 40, "MicroPython device", primary=True)
    p.badge(40, top + 120, 2)
    p.cursor(318, top + 124, click=True)
    top2 = p.window(390, 16, 350, 200, "Speichern unter")
    p.text(410, top2 + 30, "MicroPython device:  /", 13, "#555")
    p.text(410, top2 + 60, "📁 lcdlib", 13)
    p.text(410, top2 + 82, "📄 boot.py", 13)
    p.text(410, top2 + 126, "Dateiname:", 14)
    p.rect(490, top2 + 108, 230, 28, fill="#fff", stroke=BLUE, r=4, sw=2)
    p.text(500, top2 + 127, "main.py", 14)
    p.badge(726, top2 + 104, 3)
    p.button(640, top2 + 146, 80, 30, "OK", primary=True)
    p.note(20, 240, 720, ["1  Menü Datei → „Speichern unter ...“ (oder Strg + Umschalt + S)",
                          "2  „MicroPython device“ wählen   3  Dateiname main.py → OK",
                          "Ab jetzt startet das Programm bei jedem Einschalten von selbst – auch ohne PC."])
    return p.save("39_thonny_main.svg")


def bild_legende():
    os.makedirs(OUT, exist_ok=True)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28" '
           'role="img"><title>rote Nummer</title><circle cx="14" cy="14" r="12" fill="{}" '
           'stroke="#fff" stroke-width="2"/><text x="14" y="19" font-family="{}" font-size="14" '
           'fill="#fff" font-weight="bold" text-anchor="middle">1</text></svg>\n'.format(RED, FONT))
    with open(os.path.join(OUT, "legende_nummer.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    return "legende_nummer.svg"


ALLE = [bild_legende, bild_cmd_oeffnen, bild_python_download, bild_python_installer, bild_python_pruefen,
        bild_github_zip, bild_zip_entpacken, bild_extrahieren_dialog, bild_cmd_im_ordner,
        bild_cmd_im_ordner_ergebnis, bild_pip, bild_geraete_manager, bild_treiber_fehlt, bild_micropython_download,
        bild_esp32_boot, bild_flashen, bild_install_bat, bild_lcd, bild_editor,
        bild_empfaenger, bild_firewall, bild_excel, bild_thonny_download, bild_thonny_erststart,
        bild_thonny_menue, bild_thonny, bild_thonny_esptool, bild_thonny_verbunden,
        bild_thonny_ansicht, bild_thonny_upload, bild_thonny_upload_fertig, bild_thonny_examples, bild_thonny_scanner_start, bild_thonny_starten, bild_thonny_scanner,
        bild_thonny_speichern]


def main():
    names = [f() for f in ALLE]
    print("{} Bilder geschrieben nach {}".format(len(names), OUT))
    return names


if __name__ == "__main__":
    main()
