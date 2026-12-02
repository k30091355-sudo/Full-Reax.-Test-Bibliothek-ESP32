# tools/benchmark.py
# Vergleich: lcdlib gegen die klassische Methode anderer LCD-Bibliotheken
# (python_lcd / LiquidCrystal_I2C: jedes Zeichen einzeln, Bildschirm bei
# jeder Änderung neu schreiben, oft mit lcd.clear()).
#
# Gemessen wird am PC mit dem LCD-Emulator: Anzahl I²C-Übertragungen,
# gesendete Bytes und daraus die reine Bus-Zeit bei 100 kHz bzw. 400 kHz
# (9 Takte pro Byte + Start/Adresse/Stop je Übertragung).
#
#   python tools/benchmark.py

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import fake_machine  # noqa: E402

sys.modules["machine"] = fake_machine

import lcdlib  # noqa: E402
from lcdlib import state  # noqa: E402
from lcdlib.utils import timing  # noqa: E402

timing.sleep_ms = lambda ms: None         # Wartezeiten zählen wir separat


class Counter:
    def __init__(self):
        self.writes = 0
        self.bytes = 0
        self.delay_ms = 0                  # feste Wartezeiten (z. B. clear = 2-5 ms)

    def reset(self):
        self.__init__()

    def bus_ms(self, freq):
        bits = self.bytes * 9 + self.writes * 20
        return bits * 1000.0 / freq


COUNT = Counter()
_orig = fake_machine.I2C.writeto


def _counting_writeto(self, addr, data):
    COUNT.writes += 1
    COUNT.bytes += len(data)
    return _orig(self, addr, data)


fake_machine.I2C.writeto = _counting_writeto


# ---------------------------------------------------------------------------
# Nachbau der klassischen Methode (wie python_lcd: 4 Einzel-Übertragungen
# pro Zeichen, clear() mit 5 ms Pause, keine Änderungserkennung)
class ClassicLcd:
    def __init__(self, i2c, addr, rows, cols):
        self.i2c, self.addr, self.rows, self.cols = i2c, addr, rows, cols
        self.x = self.y = 0

    def _nibble(self, nib, rs):
        b = ((nib & 0x0F) << 4) | 0x08 | (0x01 if rs else 0)
        self.i2c.writeto(self.addr, bytearray([b | 0x04]))
        self.i2c.writeto(self.addr, bytearray([b]))

    def _byte(self, v, rs):
        self._nibble(v >> 4, rs)
        self._nibble(v, rs)

    def clear(self):
        self._byte(0x01, False)
        COUNT.delay_ms += 5
        self.x = self.y = 0

    def move_to(self, x, y):
        offs = (0x00, 0x40, 0x14, 0x54)
        self._byte(0x80 | (x + offs[y]), False)
        self.x, self.y = x, y

    def putstr(self, s):
        for ch in s:
            if ch == "\n":
                self.move_to(0, (self.y + 1) % self.rows)
                continue
            self._byte(ord(ch) & 0xFF, True)


def lines(*rows, cols=20):
    return [r[:cols] + " " * (cols - len(r[:cols])) for r in rows]


# ------------------------------------------------------------------ Szenarien
def scene_value_update(classic, n=60):
    """Messwert 60x aktualisieren (z. B. 1x pro Sekunde), 3 feste Zeilen."""
    for i in range(n):
        t = "{:.1f}".format(20 + (i % 7) * 0.1)
        rows = lines("MESSUNG", "Temp: " + t + " C", "Status: OK", "Taste OK = Menue")
        if classic is not None:
            classic.clear()
            classic.putstr("\n".join(r.rstrip() for r in rows))
        else:
            lcdlib.hold()
            for y, r in enumerate(rows):
                lcdlib.print_at(0, y, r)
            lcdlib.release()


def scene_menu_scroll(classic, steps=20):
    """Menü mit 8 Einträgen, 20x Pfeil nach unten/oben."""
    items = ["Eintrag " + str(i) for i in range(8)]
    pos = 0
    for s in range(steps):
        pos = (pos + (1 if s < steps // 2 else -1)) % len(items)
        top = max(0, min(pos - 1, len(items) - 3))
        rows = ["MENUE"]
        for i in range(3):
            j = top + i
            rows.append((">" if j == pos else " ") + items[j])
        rows = lines(*rows)
        if classic is not None:
            classic.clear()
            classic.putstr("\n".join(r.rstrip() for r in rows))
        else:
            lcdlib.hold()
            for y, r in enumerate(rows):
                lcdlib.print_at(0, y, r)
            lcdlib.release()


def scene_clock(classic, n=60):
    """Uhr 60 Sekunden lang, nur die Sekunden ändern sich."""
    for i in range(n):
        txt = "12:34:{:02d}".format(i)
        if classic is not None:
            classic.move_to(6, 1)
            classic.putstr(txt)
        else:
            lcdlib.print_at(6, 1, txt)


SCENES = [
    ("Messwert-Anzeige (60 Updates)", scene_value_update),
    ("Menue scrollen (20 Schritte)", scene_menu_scroll),
    ("Uhr (60 Sekunden)", scene_clock),
]


def run():
    results = []
    for title, fn in SCENES:
        fake_machine.reset()
        fake_machine.attach_lcd(20, 4, 0x27)
        lcdlib.init()
        COUNT.reset()
        fn(None)
        lib = (COUNT.writes, COUNT.bytes, COUNT.delay_ms, COUNT.bus_ms(100000), COUNT.bus_ms(400000))

        fake_machine.reset()
        emu = fake_machine.attach_lcd(20, 4, 0x27)
        lcdlib.init()                       # nur für die LCD-Initialisierung
        classic = ClassicLcd(fake_machine.I2C(0), 0x27, 4, 20)
        COUNT.reset()
        fn(classic)
        cl = (COUNT.writes, COUNT.bytes, COUNT.delay_ms, COUNT.bus_ms(100000), COUNT.bus_ms(400000))
        results.append((title, lib, cl))
        lcdlib.deinit()
        state.lcd = None
    return results


def main():
    res = run()
    print("Vergleich lcdlib  <->  klassische Methode (python_lcd / Arduino-Stil)")
    print("=" * 74)
    for title, lib, cl in res:
        print(title)
        print("  {:<22}{:>10}{:>10}{:>10}{:>14}".format("", "I2C-Pakete", "Bytes", "Pausen", "Zeit@100kHz"))
        for name, r in (("lcdlib", lib), ("klassisch", cl)):
            total = r[3] + r[2]
            print("  {:<22}{:>10}{:>10}{:>8} ms{:>11.1f} ms".format(name, r[0], r[1], r[2], total))
        t_lib = lib[3] + lib[2]
        t_cl = cl[3] + cl[2]
        if t_lib:
            print("  -> lcdlib ist ca. {:.0f}x schneller".format(t_cl / t_lib))
        print()
    print("Hinweis: reine I2C-Buszeit im Emulator, ohne Python-Rechenzeit.")
    print("Klassisch = jedes Nibble als eigene Übertragung + clear() bei jedem Neuzeichnen.")


if __name__ == "__main__":
    main()
