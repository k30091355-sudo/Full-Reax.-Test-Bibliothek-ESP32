# lcdlib – ESP32-LCD-UI
# MicroPython-Bibliothek für I²C-Zeichen-LCDs (16x2, 20x4) am ESP32.
#
# Zwei Arten der Verwendung, beliebig kombinierbar:
#   A) Normale LCD-Programmierung (wie LiquidCrystal_I2C):
#        lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
#        lcdlib.print("Hallo Welt!")
#   B) Fertige Benutzeroberflächen: Menüs, Tastaturen, Formulare, Seiten,
#      Dialoge, Statusanzeigen ...
#
# Vollständige Befehlsliste: docs/BEFEHLE.md
#
# Speicher: Menüs/Tastaturen/Widgets werden erst geladen, wenn man sie
# benutzt. So bleibt für reine LCD-Programme viel RAM frei.

import sys as _sys

from . import state
from .core.errors import LCDError, set_error_mode
from .core import i2c as _i2c
from .core import glyphs as _glyphs
from .input.buttons import PRESS, RELEASE, HOLD, REPEAT
from .menus.screen import Screen   # Basisklasse für eigene Ansichten

__version__ = "1.0.0"

EXIT = "__exit__"   # Menüfunktion gibt EXIT zurück -> Menü schließen


# ====================================================== Initialisierung
def init(cols=20, rows=4, address=0x27, sda=21, scl=22, i2c=None, required=True, **settings):
    """LCD starten.

    cols, rows   Displaygröße (16x2 oder 20x4)
    address      I²C-Adresse (z. B. 0x27 oder 0x3F, None = automatisch)
    sda, scl     ESP32-Pins
    weitere:     i2c_freq, backlight, cursor, blink, autoscroll, charset,
                 rom, overflow ("cut"/"wrap"/"error"), errors ("print"/"raise")
    required     True: ohne LCD Fehler. False: ohne LCD einfach weiterlaufen
                 (Ausgaben gehen ins Leere; Ton, Tasten, Listen, Uhr gehen)
    Kann mehrfach aufgerufen werden (z. B. nach Hardwarewechsel).
    Gibt das LCD zurück. Weitere LCDs: add_lcd(...).
    Nur Ton/Tasten ohne LCD? Dann init() ganz weglassen."""
    from .core.lcd import LCD
    settings.update(cols=cols, rows=rows, address=address, sda=sda, scl=scl)
    try:
        lcd = LCD(i2c, **settings)
    except LCDError as e:
        if required:
            raise
        _hint("LCD-Hinweis: {}\nProgramm läuft ohne Anzeige weiter.".format(e.message))
        settings.update(address=address or 0x27, check_address=False)
        lcd = LCD(_NoDisplay(), **settings)
        lcd.missing = True
    state.lcds[:] = [lcd]
    return _activate(lcd)


_hint = print           # das normale print (lcdlib.print schreibt aufs LCD)


class _NoDisplay:
    """Ersatz-I²C, wenn kein LCD angeschlossen ist: schluckt alle Daten."""

    def writeto(self, address, data, *args):
        return len(data)

    def scan(self):
        return []


def _activate(lcd):
    from .menus.screen import Navigator
    if getattr(lcd, "nav", None) is None:
        lcd.nav = Navigator(lcd, state.buttons)     # jedes LCD hat eigene Menüs
    state.lcd = lcd
    state.nav = lcd.nav
    return lcd


def add_lcd(cols=16, rows=2, address=None, sda=None, scl=None, **settings):
    """Ein WEITERES LCD anmelden (das erste kommt mit init()).

    Ohne sda/scl hängt es am selben I²C-Bus wie das erste LCD – dann
    braucht es eine andere Adresse (z. B. 0x26, über die Lötbrücken
    A0–A2 am Adapter einstellbar). address=None: freie Adresse suchen.

    Gibt das LCD zurück:  lcd2 = lcdlib.add_lcd(16, 2, address=0x26)
    Schreiben:            lcd2.print_at(0, 0, "HALLO")
    Menüs auf lcd2:       lcdlib.use(lcd2)"""
    from .core.lcd import LCD
    from .core.i2c import scan, hexaddr, LCD_ADDRESSES
    first = state.require_lcd()
    if sda is None and scl is None:
        sda, scl = first.config.sda, first.config.scl
    elif sda is None or scl is None:
        raise LCDError("add_lcd(): sda und scl beide angeben (oder beide weglassen).")
    bus = None
    for other in state.lcds:
        if (other.config.sda, other.config.scl) == (sda, scl):
            bus = other.i2c
            break
    if bus is None:                     # neuer Bus: eigene Hardware-Nummer
        from .core.i2c import create_i2c
        n = len(set((o.config.sda, o.config.scl) for o in state.lcds))
        bus = create_i2c(sda, scl, settings.get("i2c_freq", 100000), n)
        settings.setdefault("i2c_bus", n)
    used = [o.address for o in state.lcds if o.i2c is bus]
    if address is None:
        free = [a for a in scan(bus) if a in LCD_ADDRESSES and a not in used]
        free.sort(key=lambda a: a in (0x3C, 0x3D))     # 0x3C/0x3D sind meist OLEDs
        if not free:
            raise LCDError("Kein weiteres LCD gefunden (SDA={}, SCL={}).\nSchon benutzt: {}\n"
                           "Tipp: lcdlib.scan_i2c()".format(sda, scl, ", ".join(hexaddr(a) for a in used)))
        address = free[0]
    elif address in used:
        raise LCDError("Adresse {} wird schon von einem LCD benutzt.\nZwei LCDs am selben "
                       "Bus brauchen verschiedene Adressen\n(Lötbrücken A0-A2 am Adapter).".format(hexaddr(address)))
    settings.update(cols=cols, rows=rows, address=address, sda=sda, scl=scl)
    lcd = LCD(bus, **settings)
    from .menus.screen import Navigator
    lcd.nav = Navigator(lcd, state.buttons)
    state.lcds.append(lcd)
    return lcd


def use(lcd):
    """Ab jetzt gehen lcdlib-Befehle, Menüs, Tastaturen und Meldungen auf
    dieses LCD. Gibt das bisher aktive LCD zurück (zum Zurückschalten).
    Statt des LCD-Objekts geht auch die Nummer: use(1) = erstes LCD."""
    if isinstance(lcd, int):
        if not 1 <= lcd <= len(state.lcds):
            raise LCDError("use({}): Es gibt nur {} LCD(s).\nNummer 1 bis {} angeben.".format(
                lcd, len(state.lcds), len(state.lcds)))
        lcd = state.lcds[lcd - 1]
    if lcd not in state.lcds:
        raise LCDError("use(): Dieses LCD ist nicht angemeldet.\n"
                       "Erst lcd2 = lcdlib.add_lcd(...), dann lcdlib.use(lcd2).")
    before = state.lcd
    _activate(lcd)
    return before


def get_lcds():
    """Liste aller LCDs (erstes = init(), dann add_lcd() in Reihenfolge)."""
    return list(state.lcds)


def deinit(clear=True, backlight_off=False):
    """Verbindung zu allen LCDs beenden."""
    if state.lcd is None:
        return
    for lcd in state.lcds or [state.lcd]:
        if clear:
            lcd.clear()
        if backlight_off:
            lcd.backlight_off()
    state.lcd = None
    state.nav = None
    state.lcds[:] = []


def config(**settings):
    """Einstellungen zur Laufzeit ändern, z. B. config(overflow="wrap")."""
    lcd = state.require_lcd()
    lcd.config.update(**settings)
    c = lcd.config
    if "errors" in settings:
        set_error_mode(c.errors)
    if "charset" in settings or "rom" in settings:
        lcd.charset.set_mode(c.charset, c.rom)
        lcd.redraw()
    if "backlight" in settings:
        lcd.backlight(c.backlight)
    if "cursor" in settings or "blink" in settings:
        lcd.renderer.cursor_visible = c.cursor
        lcd.renderer.cursor_blink = c.blink
        lcd.flush()
    if "autoscroll" in settings:
        lcd.autoscroll(c.autoscroll)
    return c.as_dict()


def lcd():
    """Das LCD-Objekt (für objektorientierte Nutzung)."""
    return state.require_lcd()


def scan_i2c(sda=21, scl=22, freq=100000, show=True):
    """I²C-Geräte suchen und anzeigen."""
    bus = state.lcd.i2c if state.lcd else None
    return _i2c.scan_i2c(bus, sda, scl, freq, show)


def get_address():
    return state.require_lcd().address


def get_size():
    return state.require_lcd().get_size()


def width():
    return state.require_lcd().cols


def height():
    return state.require_lcd().rows


# ============================================================ Tasten
class _ButtonsAPI:
    """lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
    lcdlib.buttons.update()  (Tasten einlesen)"""

    def __call__(self, up=None, down=None, left=None, right=None, ok=None,
                 pull="up", active_low=None, debounce=None, **extra):
        state.buttons.setup(up, down, left, right, ok, pull, active_low, **extra)
        if debounce is not None:
            state.buttons.set_debounce(debounce)
        return state.buttons

    def update(self):
        state.buttons.update()

    def add(self, name, pin, pull="up", active_low=None):
        state.buttons.add(name, pin, pull, active_low)

    def clear(self):
        state.buttons.clear()

    def manager(self):
        return state.buttons


buttons = _ButtonsAPI()


def set_debounce(ms):
    """Entprellzeit in Millisekunden (Standard 30)."""
    state.buttons.set_debounce(ms)


def set_repeat(delay_ms=None, rate_ms=None, enabled=True, hold_ms=None):
    """Tastenwiederholung: Verzögerung bis zur ersten Wiederholung und
    Abstand zwischen Wiederholungen (ms)."""
    state.buttons.set_repeat(delay_ms, rate_ms, enabled, hold_ms)


def step_on_release(on=True):
    """True (Standard): Menüs, Tastaturen usw. gehen erst beim Loslassen
    einer Taste weiter; Halten scrollt nicht. False: schon beim Drücken,
    mit automatischer Wiederholung beim Halten (siehe set_repeat)."""
    state.buttons.step_on_release(on)


def button_pressed(name):
    return state.buttons.pressed(name)


def button_released(name):
    return state.buttons.released(name)


def button_held(name, ms=None):
    return state.buttons.held(name, ms)


def button_repeat(name):
    return state.buttons.repeat(name)


def get_button():
    """Zuletzt gedrückte Taste ("up", "down", "left", "right", "ok") oder None."""
    return state.buttons.get()


def wait_button(names=None, timeout_ms=None):
    """Auf einen Tastendruck warten. Gibt den Tastennamen zurück."""
    return state.buttons.wait(names, timeout_ms)


def wait_ok(timeout_ms=None):
    return state.buttons.wait(("ok",), timeout_ms)


def press(name, kind=PRESS):
    """Tastendruck simulieren (z. B. Fernsteuerung über REPL)."""
    state.buttons.inject(name, kind)


def on_button(name, func):
    """Globale Funktion für eine Taste (wenn keine Ansicht sie benutzt).
    Wird in lcdlib.update() bzw. in laufenden Menüs ausgeführt."""
    nav = state.require_nav()
    nav.global_handlers[name] = func


def update():
    """Ein Durchlauf ohne Warten: Tasten lesen, Ereignisse ausführen,
    Anzeige aktualisieren. Für eigene Hauptschleifen."""
    if state.nav is None:
        state.buttons.update()
        return
    state.nav.step()


def set_idle(seconds, action="backlight", on_wake=None):
    """Energiesparen: nach 'seconds' ohne Tastendruck Licht aus.
    action: "backlight" (Licht aus), "display" (Display + Licht aus) oder
    eine eigene Funktion. on_wake: Funktion beim Aufwachen.
    Der erste Tastendruck weckt nur auf. set_idle(0) schaltet es ab.
    Wirkt in Menüs/Seiten und in eigenen Schleifen mit lcdlib.update()."""
    state.require_lcd()
    state.nav.set_idle(seconds, action, on_wake)


def is_sleeping():
    return bool(state.nav and state.nav.sleeping)


def wake():
    if state.nav:
        state.nav.wake()


# ============================================================ LCD-Befehle
def clear():
    state.require_lcd().clear()


def home():
    state.require_lcd().home()


def print(*values, sep=" "):  # noqa: A001 (bewusst wie bei LCD-Bibliotheken)
    return state.require_lcd().print(*values, sep=sep)


def print_at(x, y, *values, sep=" "):
    return state.require_lcd().print_at(x, y, *values, sep=sep)


def print_number(value, decimals=None, x=None, y=None, width=None, align="right"):
    return state.require_lcd().print_number(value, decimals, x, y, width, align)


def print_line(y, text="", align="left"):
    return state.require_lcd().print_line(y, text, align)


def print_center(y, text):
    return state.require_lcd().print_center(y, text)


def print_right(y, text):
    return state.require_lcd().print_right(y, text)


def print_wrap(text, y=0):
    return state.require_lcd().print_wrap(text, y)


def clear_line(y):
    return state.require_lcd().clear_line(y)


def clear_area(x, y, width):
    return state.require_lcd().clear_area(x, y, width)


def set_cursor(x, y):
    return state.require_lcd().set_cursor(x, y)


def get_cursor():
    return state.require_lcd().get_cursor()


def cursor_on():
    state.require_lcd().cursor_on()


def cursor_off():
    state.require_lcd().cursor_off()


def cursor_blink(on=True):
    state.require_lcd().cursor_blink(on)


def display_on():
    state.require_lcd().display_on()


def display_off():
    state.require_lcd().display_off()


def backlight_on():
    state.require_lcd().backlight_on()


def backlight_off():
    state.require_lcd().backlight_off()


def backlight(on=None):
    return state.require_lcd().backlight(on)


def scroll_left(steps=1):
    state.require_lcd().scroll_left(steps)


def scroll_right(steps=1):
    state.require_lcd().scroll_right(steps)


def autoscroll(on=True):
    state.require_lcd().autoscroll(on)


def left_to_right():
    state.require_lcd().left_to_right()


def right_to_left():
    state.require_lcd().right_to_left()


def create_char(slot, glyph):
    return state.require_lcd().create_char(slot, glyph)


def free_char(slot):
    state.require_lcd().free_char(slot)


def write_char(code, x=None, y=None):
    return state.require_lcd().write_char(code, x, y)


def define_glyph(name, glyph):
    _glyphs.define(name, glyph)


def write_glyph(name, x=None, y=None):
    return state.require_lcd().write_glyph(name, x, y)


def glyph_names():
    return _glyphs.names()


def set_charset(mode="GERMAN", rom=None):
    lcd = state.require_lcd()
    lcd.set_charset(mode, rom)
    lcd.redraw()


def map_char(ch, target):
    state.require_lcd().map_char(ch, target)


def command(cmd):
    state.require_lcd().command(cmd)


def write(data):
    state.require_lcd().write(data)


def redraw():
    state.require_lcd().redraw()


def flush():
    state.require_lcd().flush()


def hold():
    """Ausgaben sammeln; mit release() gemeinsam übertragen."""
    state.require_lcd().hold()


def release():
    state.require_lcd().release()


def reinit():
    state.require_lcd().reinit()


# ============================================================ Menüs & Co.
# (Fabrikfunktionen: Module werden erst bei Bedarf geladen)
def Menu(title="", *args, **kw):
    from .menus.menu import Menu as _M
    return _M(title, *args, **kw)


def Keyboard(title="TEXT", *args, **kw):
    from .menus.keyboard import Keyboard as _K
    return _K(title, *args, **kw)


def NumberKeyboard(title="ZAHL", *args, **kw):
    from .menus.keyboard import NumberKeyboard as _N
    return _N(title, *args, **kw)


def Form(title=None, *args, **kw):
    from .menus.form import Form as _F
    return _F(title, *args, **kw)


def Page(title="", *args, **kw):
    from .menus.pages import Page as _P
    return _P(title, *args, **kw)


def run(screen, names=None):
    """Zwei Verwendungen:
    lcdlib.run(ansicht)            Ansicht (Screen) blockierend ausführen,
                                   gibt ihr Ergebnis zurück.
    lcdlib.run(An, globals())      Funktion starten (ganz unten im Programm
                                   statt An()). Stürzt das Programm ab, steht
                                   in der Kommandozeile, was man ändern muss
                                   (Zeile, Bedeutung, Lösung, „Meintest du …?“)."""
    if isinstance(screen, Screen) or not callable(screen):
        return state.require_nav().run(screen)
    return _run_safe(screen, names)


# ------------------------------------------------------------ Eingaben
def _step_value(res):
    if res is None:
        return None
    how, value = res
    return value if how == "next" else None


def input_text(title="TEXT", max_length=None, value="", min_length=0,
               allow_empty=True, space=True, password=False, back=False):
    """Text mit der Buchstabentastatur eingeben. Rückgabe: Text.
    Es gibt keinen Bildschirm davor, darum hat die Tastatur kein <--.
    back=True: <-- anzeigen, dann Rückgabe None bei <-- (z. B. Abbrechen).
    Mehrere Eingaben mit <-- dazwischen: lcdlib.Form."""
    kb = Keyboard(title, value, max_length=max_length, min_length=min_length,
                  allow_empty=allow_empty, space=space, password=password, back=back)
    return _step_value(run(kb))


def input_password(title="PASSWORT", max_length=None, min_length=1, back=False):
    return input_text(title, max_length, "", min_length, False, True, True, back)


def input_number(title="ZAHL", min_value=None, max_value=None, max_length=None,
                 value=None, decimal=False, allow_empty=False, back=False):
    """Zahl mit der Zahlentastatur eingeben.
    Rückgabe: int (bzw. float bei decimal=True). Kein <-- (kein Bildschirm davor);
    back=True: <-- anzeigen, dann Rückgabe None bei <--."""
    nk = NumberKeyboard(title, value, min_value=min_value, max_value=max_value,
                        max_length=max_length, decimal=decimal, allow_empty=allow_empty,
                        back=back)
    return _step_value(run(nk))


def input_pin(title="PIN", length=4, back=False):
    """PIN eingeben (verdeckt). Rückgabe als Text, z. B. "0815"."""
    nk = NumberKeyboard(title, None, max_length=length, min_length=length,
                        as_string=True, password=True, back=back)
    return _step_value(run(nk))


def input_yes_no(question, default=True):
    from .ui.widgets import confirm as _c
    return _c(question, default=default)


def input_option(title, options, value=None):
    """Eine Option aus einer Liste wählen (Menüliste). Gibt die Option zurück."""
    m = Menu(title, back_item=None)
    for o in options:
        m.add(str(o), None, value=o)
    if value in options:
        m.index = list(options).index(value)
    return run(m)


# ------------------------------------------------------------ Seiten
def open_page(screen):
    from .menus import pages
    return pages.open_page(screen)


def back():
    from .menus import pages
    return pages.back()


def next_page():
    from .menus import pages
    return pages.next_page()


def previous_page():
    from .menus import pages
    return pages.previous_page()


def get_current_page():
    from .menus import pages
    return pages.get_current_page()


def refresh_page():
    from .menus import pages
    pages.refresh_page()


def set_home_page(screen):
    from .menus import pages
    pages.set_home_page(screen)


def set_pages(page_list):
    from .menus import pages
    pages.set_pages(page_list)


def go_home():
    from .menus import pages
    pages.go_home()


def close_page():
    from .menus import pages
    pages.close_page()


def start(home=None):
    """Programm dauerhaft mit Startseite/Hauptmenü ausführen."""
    from .menus import pages
    pages.start(home)


def history():
    """Liste der zuletzt geöffneten Ansichten (Titel)."""
    return list(state.nav.history) if state.nav else []


# ------------------------------------------------------------ UI-Elemente
def message(text, seconds=2.0, title=None):
    from .ui import widgets
    return widgets.message(text, seconds, title)


def alert(text, title="WARNUNG", seconds=None):
    from .ui import widgets
    return widgets.alert(text, title, seconds)


def error(text, title="FEHLER", seconds=None):
    from .ui import widgets
    return widgets.error(text, title, seconds)


def confirm(question, yes="JA", no="NEIN", default=True, center=False):
    from .ui import widgets
    return widgets.confirm(question, yes, no, default, center)


def info(text, button="WEITER", center=False):
    """Seite mit Text und nur einer Taste (z. B. „→ WEITER“ oder „→ JA“).
    Wartet auf OK. Langer Text wird umgebrochen. center=True: zentriert."""
    from .ui import widgets
    return widgets.info(text, button, center)


# ================================================================ Listen
#   zeiten = lcdlib.Liste("Reaktionszeit")   gespeicherte Liste (bleibt ohne Strom)
#   zeiten.add(253)                          Wert anhängen + speichern
#   lcdlib.send_lists()                      alle Listen an Excel (je Liste eine Spalte)
def Liste(name):
    """Liste, die dauerhaft gespeichert wird (Flash oder SD-Karte).
    Gibt es sie schon, werden die gespeicherten Werte weiterbenutzt."""
    from .lists import Liste as _L
    return _L(name)


def list_names():
    """Namen aller gespeicherten Listen."""
    from . import lists
    return lists.names()


def send_lists(ip=None, port=None, lists=None, show=True):
    """Alle Listen (oder lists=[...]) per WLAN an den PC senden.
    In Excel (listen.csv) wird jede Liste eine Spalte. Vorher WLAN mit
    transfer.connect(...) verbinden. Gibt True/False zurück."""
    from . import lists as _lists
    return _lists.send(ip, port, lists, show)


# ================================================================ Ton (wie Arduino)
#   LAUTSPRECHER = 4
#   lcdlib.tone(LAUTSPRECHER, 440)        Dauerton 440 Hz
#   lcdlib.tone(LAUTSPRECHER, 440, 500)   440 Hz für 500 ms
#   lcdlib.noTone(LAUTSPRECHER)           aus
def tone(pin, frequency, duration=None):
    """Ton am Pin (Piezo oder Lautsprecher über Transistor/Verstärker).
    frequency in Hz. Ohne duration: Dauerton bis noTone(pin).
    Mit duration (ms): spielt so lange und macht dann weiter."""
    from . import sound
    if sound.kind() != "pwm" or sound._s["pins"] != (pin,):
        if not sound.init(pin=pin):
            return False
    return sound.tone(frequency, duration, wait=duration is not None)


def noTone(pin=None):
    """Ton am Pin sofort aus (pin darf auch fehlen)."""
    from . import sound
    if pin is None or sound._s["pins"] == (pin,):
        sound.stop()


no_tone = noTone


def toggle(title, value=False, on="AN", off="AUS"):
    from .ui import widgets
    return widgets.toggle(title, value, on, off)


def selector(title, options, value=None):
    from .ui import widgets
    return widgets.selector(title, options, value)


def counter(title, value=0, min_value=None, max_value=None, step=1, unit="",
            big_step=None, decimals=None):
    from .ui import widgets
    return widgets.counter(title, value, min_value, max_value, step, unit, big_step, decimals)


def progress(value, max_value=100, label=None, row=None, style="bar", show_percent=True):
    from .ui import widgets
    return widgets.progress(value, max_value, label, row, style, show_percent)


def Progress(label=None, max_value=100, style="bar", row=None):
    from .ui import widgets
    return widgets.Progress(label, max_value, style, row)


def loading(text="LADEN", seconds=2.0):
    from .ui import widgets
    return widgets.loading(text, seconds)


def Loading(text="LADEN", row=None, interval_ms=200):
    from .ui import widgets
    return widgets.Loading(text, row, interval_ms)


def status(items, title=None):
    from .ui import widgets
    return widgets.status(items, title)


def value(label, val, row=0, unit="", decimals=None, align="left"):
    from .ui import widgets
    return widgets.value(label, val, row, unit, decimals, align)


def temperature(t, x=0, y=0, unit="C", decimals=1, label=None):
    from .ui import widgets
    return widgets.temperature(t, x, y, unit, decimals, label)


def battery(level, x=None, y=0, show_percent=False):
    from .ui import widgets
    return widgets.battery(level, x, y, show_percent)


def icon(name, x, y):
    from .ui import widgets
    return widgets.icon(name, x, y)


def Timer(countdown_s=None):
    from .ui import widgets
    return widgets.Timer(countdown_s)


def clock(x=0, y=0, seconds=True, date=False):
    from .ui import widgets
    return widgets.clock(x, y, seconds, date)


def ScrollText(text, row=0, x=0, width=None, speed_ms=300, gap=4):
    from .ui import widgets
    return widgets.ScrollText(text, row, x, width, speed_ms, gap)


def scroll_text(text, row=0, loops=1, speed_ms=300):
    from .ui import widgets
    return widgets.scroll_text(text, row, loops, speed_ms)


# ================================================================ Fehler-Hilfe
#   lcdlib.run(An, globals())    statt  An()  ganz unten im Programm:
#   bei einem Absturz steht in der Kommandozeile, was man ändern muss.
#   (lcdlib.run steht oben bei den Ansichten und ruft _run_safe auf.)
def _run_safe(main, names=None):
    state.in_run += 1
    try:
        return main()
    except KeyboardInterrupt:
        snd = _sys.modules.get(__name__ + ".sound")
        if snd is not None:
            snd.stop()
        _hint("Programm gestoppt (STOP / Strg+C).")
    except Exception as e:
        import gc
        gc.collect()
        try:
            from . import hilfe
        except MemoryError:
            _hint("Absturz: {}: {}\nZu wenig RAM für die Fehler-Hilfe – siehe "
                  "docs/FEHLER.md.".format(type(e).__name__, e))
            return None
        hilfe.crash(e, names)
    finally:
        state.in_run -= 1
    return None


def explain(error, names=None):
    """Erklärung zu einer Ausnahme als Text (z. B. in try/except: print(...)).
    Geht auch mit dem Text einer Fehlermeldung."""
    from . import hilfe
    if isinstance(error, BaseException):
        return hilfe.explain(error, names)
    return hilfe.explain_str(str(error), names)


def erklaere(fehler=None, names=None):
    """Fehler auf Deutsch erklären (ausgeben). Drei Arten:
    lcdlib.erklaere()                     den letzten Fehler (aus Menü/run)
    lcdlib.erklaere("NameError: ...")     eine eingefügte rote Meldung
    except Exception as e: lcdlib.erklaere(e)   in eigenem try/except"""
    from . import hilfe
    return hilfe.erklaere(fehler, names)


def warum():
    """Warum ist das Programm abgestürzt? Erklärt den letzten Fehler."""
    return erklaere()


def fehlerhilfe(an=True):
    """Fehler in Menü- und Tastenfunktionen automatisch erklären (Standard: an)."""
    state.fehlerhilfe = bool(an)


def credits(lines, speed=0.7, center=True, loops=1, skip=True):
    """Text von unten nach oben durchlaufen lassen (Abspann).
    speed = Sekunden pro Zeile. Taste bricht ab (skip=True)."""
    from .ui import widgets
    return widgets.credits(lines, speed, center, loops, skip)


def sleep_ms(ms):
    """Warten, während Tasten weiter gelesen werden."""
    from .utils import timing
    start_t = timing.ticks_ms()
    while timing.ticks_diff(timing.ticks_ms(), start_t) < ms:
        state.buttons.update()
        timing.sleep_ms(10)
