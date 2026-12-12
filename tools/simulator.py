#!/usr/bin/env python3
"""
simulator.py – lcdlib-Programme am PC ausprobieren, ganz ohne ESP32.

Ein emuliertes LCD wird im Terminal angezeigt; die fünf Tasten bedienst du
mit der Tastatur:

    w / Pfeil hoch      = HOCH         s / Pfeil runter = RUNTER
    a / Pfeil links     = LINKS        d / Pfeil rechts = RECHTS
    Enter / Leertaste   = OK           q                = Beenden

Aufruf (im Hauptordner des Repositorys):
    python tools/simulator.py examples/einfach/04_menue.py
    python tools/simulator.py examples/schwer/05_tastatur.py --size 16x2
    python tools/simulator.py examples/einfach/23_oled_emojis.py --oled 2

Windows ganz einfach: deine .py-Datei mit der Maus auf
tools/simulator_windows.bat ziehen (geht auch nur mit Thonny, ohne extra Python).

Unter dem LCD steht, was deine eigenen Ausgänge machen:
    ● AN: Pin 2              – z. B. LED = Pin(2, Pin.OUT) ist an
    ♪ Ton 1000 Hz an Pin 4   – tone(), sound oder piezo spielt gerade
Taster, die zugleich Menütasten sind (z. B. right=14), drückst du mit der
Menütaste (d / Pfeil rechts) – Pin(14).value() sieht den Druck dann auch.

OLEDs (from lcdlib import oled) werden automatisch mit angezeigt, wenn das
Programm sie benutzt (--oled 1 oder 2 erzwingt die Anzahl, --oled 0 keine).
--png bild.png speichert am Ende ein Bild der OLEDs.

Hinweis: Linux/macOS-Terminal oder Windows (msvcrt). Eigene Zeichen werden
als Platzhalter angezeigt, invertierte Zeichen (Markierung) in [eckigen
Klammern] bzw. farbig.
"""

import argparse
import os
import runpy
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools import fake_machine  # noqa: E402

sys.modules["machine"] = fake_machine
fake_machine.install_micropython_time()     # ticks_ms, sleep_ms … wie auf dem ESP32

# network/ntptime-Ersatz, damit WLAN-Beispiele nicht abstürzen
import types  # noqa: E402

_net = types.ModuleType("network")
_net.STA_IF = 0


class _WLAN:
    def __init__(self, *a):
        self._c = False

    def active(self, *a):
        return True

    def connect(self, *a):
        self._c = True

    def isconnected(self):
        return self._c

    def ifconfig(self):
        return ("127.0.0.1", "255.255.255.0", "127.0.0.1", "8.8.8.8")

    def disconnect(self):
        self._c = False


_net.WLAN = _WLAN
sys.modules.setdefault("network", _net)

from lcdlib import state  # noqa: E402
from lcdlib.core import glyphs  # noqa: E402

INVERT = "\033[7m"
RESET = "\033[0m"

_names = {}
for _n in ("Ä", "Ö", "Ü", "\\", "~"):
    _names[glyphs.get(_n)] = (_n, False)
    _names[glyphs.get("inv:" + _n)] = (_n, True)
_special = {"bs_l": "⌫", "bs_r": "x", "space": "␣", "up": "↑", "down": "↓",
            "bar1": "▏", "bar2": "▎", "bar3": "▍", "bar4": "▌", "check": "✓",
            "bell": "♪", "heart": "♥", "lock": "⚿", "wifi": "≈", "thermo": "θ", "deg": "°"}
for _n, _t in _special.items():
    _names[glyphs.get(_n)] = (_t, False)
    _names[glyphs.get("inv:" + _n)] = (_t, True)
for _i in range(6):
    _names[glyphs.get("bat" + str(_i))] = ("▯▯▮▮█"[min(_i, 4)], False)
for _ch in glyphs._FONT:
    _names[glyphs.get("inv:" + _ch)] = (_ch, True)

ROM = fake_machine.ROM_TO_TEXT


def render(emu):
    lines = []
    lines.append("┌" + "─" * emu.cols + "┐")
    for r in range(emu.rows):
        s = ""
        for c in emu.codes(r):
            if c < 8:
                txt, inv = _names.get(emu.glyph(c), ("#", False))
                s += (INVERT + txt + RESET) if inv else txt
            elif 0x20 <= c < 0x7E and c != 0x5C:
                s += chr(c)
            else:
                s += ROM.get(c, "?")
        lines.append("│" + s + "│")
    lines.append("└" + "─" * emu.cols + "┘")
    lines.append("w/a/s/d oder Pfeile, Enter=OK, q=Ende" + ("  Licht AUS" if not emu.backlight else ""))
    aus = ausgaenge()
    if aus:
        lines.append(aus)
    return "\n".join(lines)


def ausgaenge():
    """Zeile mit eigenen Ausgängen: LED an (Pin(2, Pin.OUT).on()) und Ton
    (tone(), sound, piezo). Leer, wenn nichts an ist."""
    teile = []
    toene = {p: o._freq for p, o in fake_machine.PWM.active.items() if o._duty > 0}
    an = sorted(p for p in fake_machine.Pin._out
                if fake_machine.Pin._levels.get(p) == 1 and p not in fake_machine.PWM.active)
    if an:
        teile.append("● AN: " + ", ".join("Pin {}".format(p) for p in an))
    for p in sorted(toene):
        teile.append("♪ Ton {} Hz an Pin {}".format(toene[p], p))
    return "   ".join(teile)


def press(name):
    """Taste drücken: Hat die Taste einen Pin, wird der Pin kurz auf
    „gedrückt“ gesetzt (wie echt – so geht auch Pin(27).value() im eigenen
    Programm), sonst wird der Tastendruck direkt eingespritzt."""
    from lcdlib import state
    b = state.buttons.buttons.get(name)
    pin = getattr(b, "pin_number", None)
    if pin is None or getattr(b, "simulated", False):
        state.buttons.inject(name)
        return
    active = 0 if getattr(b, "active_low", True) else 1
    fake_machine.Pin._levels[pin] = active
    threading.Timer(0.15, lambda: fake_machine.Pin._levels.__setitem__(pin, 1 - active)).start()


def key_reader(stop):
    """Liest Tasten und gibt sie als Tastendrücke an lcdlib weiter."""
    mapping = {"w": "up", "s": "down", "a": "left", "d": "right",
               "\r": "ok", "\n": "ok", " ": "ok"}
    if not sys.stdin.isatty():              # z. B. Eingabe aus einer Datei
        while not stop.is_set():
            ch = sys.stdin.read(1)
            if ch == "" or ch == "q":
                os._exit(0)
            if ch in mapping:
                press(mapping[ch])
                time.sleep(0.4)
        return
    if os.name == "nt":
        import msvcrt
        while not stop.is_set():
            if msvcrt.kbhit():
                ch = msvcrt.getwch()
                if ch in ("\x00", "\xe0"):
                    ch = {"H": "w", "P": "s", "K": "a", "M": "d"}.get(msvcrt.getwch(), "")
                if ch == "q":
                    os._exit(0)
                if ch in mapping:
                    press(mapping[ch])
            time.sleep(0.01)
        return
    import termios
    import tty
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        while not stop.is_set():
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                seq = sys.stdin.read(2)
                ch = {"[A": "w", "[B": "s", "[D": "a", "[C": "d"}.get(seq, "")
            if ch == "q":
                termios.tcsetattr(fd, termios.TCSADRAIN, old)
                os._exit(0)
            if ch in mapping:
                press(mapping[ch])
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def render_all(emu, oleds):
    out = render(emu)
    if oleds:
        from tools import oled_bild
        out += "\n" + oled_bild.braille(oleds)
    return out


def screen_printer(emu, stop, oleds=()):
    last = None
    while not stop.is_set():
        out = render_all(emu, oleds)
        if out != last:
            sys.stdout.write("\033[H\033[J" + out + "\n")
            sys.stdout.flush()
            last = out
        time.sleep(0.05)


def main():
    p = argparse.ArgumentParser(description="lcdlib-Simulator")
    p.add_argument("script", help="Python-Datei (z. B. examples/einfach/04_menue.py)")
    p.add_argument("--size", default="20x4", help="16x2 oder 20x4")
    p.add_argument("--address", default="0x27")
    p.add_argument("--oled", type=int, default=None, help="Anzahl OLEDs: 0, 1 oder 2")
    p.add_argument("--oled-chip", default="SSD1306", help="SSD1306 oder SH1106")
    p.add_argument("--png", default=None, help="am Ende ein Bild der OLEDs speichern")
    a = p.parse_args()
    if os.name == "nt":
        os.system("")       # Windows-Konsole: Steuerzeichen (Bild löschen, Farben) einschalten
    cols, rows = (int(x) for x in a.size.lower().split("x"))
    emu = fake_machine.attach_lcd(cols, rows, int(a.address, 16))
    n_oled = a.oled
    if n_oled is None:
        try:
            src = open(a.script, encoding="utf-8").read()
        except OSError:
            src = ""
        n_oled = 2 if ("import oled" in src or "lcdlib.oled" in src) else 0
    oleds = [fake_machine.attach_oled(0x3C + i, a.oled_chip.upper()) for i in range(min(2, n_oled))]
    # Uhrzeitmodul (DS3231) mit der Uhrzeit des PCs (Normalzeit, wie im echten Modul)
    import time as _t
    _std = _t.gmtime(_t.time() + 3600)
    fake_machine.attach_rtc("DS3231", tuple(_std[:6]))
    # Beispiele rufen lcdlib.init(cols=20, rows=4 ...) auf: Größe anpassen
    import lcdlib
    _orig_init = lcdlib.init

    def sim_init(*args, **kw):
        kw["cols"], kw["rows"] = cols, rows
        kw["address"] = int(a.address, 16)
        return _orig_init(**kw)
    lcdlib.init = sim_init
    stop = threading.Event()
    threading.Thread(target=key_reader, args=(stop,), daemon=True).start()
    threading.Thread(target=screen_printer, args=(emu, stop, oleds), daemon=True).start()
    try:
        runpy.run_path(a.script, run_name="__main__")
        time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        print(render_all(emu, oleds))
        if a.png and oleds:
            from tools import oled_bild
            oled_bild.png(a.png, oleds)
            print("Bild gespeichert:", a.png)
        print("Programm beendet.")


if __name__ == "__main__":
    main()
