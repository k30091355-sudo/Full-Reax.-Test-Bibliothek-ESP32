# lcdlib/sd/ui.py
# SD-Karte und LCD zusammen: Datei auswählen, Datei anzeigen, Dateiname
# eingeben, Speicherplatz anzeigen.

from .files import listdir, exists, read_lines
from .manager import info, format_size
from ..menus.screen import Screen
from ..utils.text import truncate, pad_right
from .. import state


def choose_file(folder="", title="DATEI WÄHLEN", ending=None, folders=True):
    """Datei per Menü auswählen. Gibt den Pfad (relativ zur Karte) oder None.
    ending: z. B. ".csv" um nur CSV-Dateien zu zeigen."""
    from ..menus.menu import Menu
    while True:
        entries = listdir(folder, True)
        m = Menu(title + (" /" + folder if folder else ""), back_item="Zurück")
        m.exit_on_left = True
        for name, is_dir, sz in entries:
            if is_dir:
                if folders:
                    m.add(name + "/", None, value=("dir", name))
            elif ending is None or name.lower().endswith(ending.lower()):
                m.add(name, None, value=("file", name))
        if not m.items:
            m.add("(LEER)", None, enabled=False)
        res = state.require_nav().run(m)
        if res is None:
            if folder:
                folder = "/".join(folder.split("/")[:-1])
                continue
            return None
        kind, name = res
        full = (folder + "/" + name) if folder else name
        if kind == "dir":
            folder = full
            continue
        return full


class TextViewer(Screen):
    """Textdatei zeilenweise anzeigen. ↑/↓ scrollen, ←/→ seitlich, OK/← zurück."""

    def __init__(self, name):
        Screen.__init__(self)
        self.title = name
        self.name = name
        self.top = 0
        self.xoff = 0
        self.lines = []
        self.total = 0

    def _load(self, lcd):
        # nur die sichtbaren Zeilen lesen
        self.lines = list(read_lines(self.name, self.top, lcd.rows))

    def draw(self, lcd):
        self._load(lcd)
        for i in range(lcd.rows):
            line = self.lines[i] if i < len(self.lines) else ""
            lcd.renderer.text(0, i, pad_right(line[self.xoff:], lcd.cols))

    def handle(self, name, kind):
        if name == "down":
            if len(self.lines) >= state.lcd.rows:
                self.top += 1
                return True
            return False
        if name == "up":
            if self.top > 0:
                self.top -= 1
                return True
            return False
        if name == "right":
            self.xoff += 4
            return True
        if name == "left":
            if self.xoff > 0:
                self.xoff = max(0, self.xoff - 4)
                return True
            if kind == "press":
                self.close()
                return True
            return False
        if name == "ok" and kind == "press":
            self.close()
            return True
        return False


def show_file(name):
    """Datei auf dem LCD anzeigen (blockierend bis OK/←)."""
    if not exists(name):
        from ..ui.widgets import error
        return error("DATEI FEHLT")
    return state.require_nav().run(TextViewer(name))


def show_info():
    """Speicherplatz auf dem LCD anzeigen."""
    from ..ui.widgets import status
    i = info()
    status([("FREI", format_size(i["free"])),
            ("BELEGT", "{}%".format(i["percent"])),
            ("GESAMT", format_size(i["total"]))], title="SD-KARTE")


def input_filename(title="DATEINAME", ending=".csv", max_length=12):
    """Dateinamen mit der Tastatur eingeben (Leerzeichen werden zu _)."""
    from .. import input_text
    name = input_text(title, max_length=max_length, allow_empty=False)
    if not name:
        return None
    name = name.replace(" ", "_")
    if ending and not name.lower().endswith(ending.lower()):
        name += ending
    return truncate(name, 64)
