# OLED-Modul: Treiber, zwei OLEDs als eine Fläche, Text, Emojis, Lauftext.
# Geprüft wird immer gegen den Emulator (tools/fake_machine.OLEDEmu): Was dort
# "auf dem Glas" leuchtet, muss genau dem Bild im Speicher entsprechen.
import random

import pytest

import lcdlib
from lcdlib import oled, state
from lcdlib.core.errors import LCDError, set_error_mode
from lcdlib.oled import emoji_draw as em
from lcdlib.oled import font
from lcdlib.utils import timing
from tools import fake_machine


class Clock:
    def __init__(self):
        self.t = 1000
        self.sleeps = 0

    def ticks_ms(self):
        return self.t

    def sleep(self, ms):
        self.t += max(1, int(ms))
        self.sleeps += 1


@pytest.fixture
def clock():
    """Uhr ohne LCD (OLED allein)."""
    lcdlib.deinit(clear=False)
    fake_machine.reset()
    c = Clock()
    old = (timing.ticks_ms, timing.ticks_diff, timing.sleep_ms)
    timing.ticks_ms = c.ticks_ms
    timing.ticks_diff = lambda a, b: a - b
    timing.sleep_ms = c.sleep
    state.buttons.__init__()
    oled.deinit()
    yield c
    oled.deinit()
    set_error_mode("print")
    timing.ticks_ms, timing.ticks_diff, timing.sleep_ms = old


@pytest.fixture
def two(clock):
    a = fake_machine.attach_oled(0x3C)
    b = fake_machine.attach_oled(0x3D)
    assert oled.init()
    return a, b


@pytest.fixture
def one(clock):
    a = fake_machine.attach_oled(0x3C)
    assert oled.init()
    return a


def canvas():
    return oled._s["scr"].canvas


def glass(emus, flip=False):
    """Bild auf dem Glas: Funktion (x, y) über die ganze Fläche."""
    def get(x, y):
        e = emus[x // 128]
        return e.pixel(x % 128, y)
    return get


def same(emus):
    """Emulator zeigt genau das Bild im Speicher?"""
    cv = canvas()
    get = glass(emus)
    for y in range(cv.h):
        for x in range(cv.w):
            assert get(x, y) == cv.get(x, y), (x, y)
    return True


def lit(e, x0=0, x1=128):
    return sum(e.pixel(x, y) for y in range(e.height) for x in range(x0, x1))


def raises(fn, *a, **k):
    set_error_mode("raise")
    try:
        with pytest.raises(LCDError) as e:
            fn(*a, **k)
        return str(e.value)
    finally:
        set_error_mode("print")


# ================================================================ Start
def test_zwei_oleds_automatisch(two, capsys):
    a, b = two
    assert oled.count() == 2 and oled.width() == 256 and oled.height() == 64
    assert a.on and b.on and a.seg_remap and a.com_dec
    assert a.data_bytes == 1024 and b.data_bytes == 1024        # Start: alles gelöscht
    oled.info()
    out = capsys.readouterr().out
    assert "OLED links: Adresse 0x3C" in out and "OLED rechts: Adresse 0x3D" in out
    assert "256 x 64" in out


def test_ohne_init_beim_ersten_befehl(clock):
    a = fake_machine.attach_oled(0x3C)
    assert not oled.is_ready()
    assert oled.print("Hallo")
    assert oled.is_ready() and oled.count() == 1 and oled.width() == 128
    assert lit(a) > 0


def test_kein_oled_meldet_nur_einmal(clock, capsys):
    assert oled.print("a") is False
    assert oled.emoji("herz") is False
    assert oled.print_line(0, "b") is False
    out = capsys.readouterr().out
    assert out.count("Kein OLED gefunden") == 1
    assert "OLED-FEHLER" in out and "SDA" in out
    fake_machine.attach_oled(0x3C)
    assert oled.init() and oled.print("jetzt")              # init() versucht neu


def test_count_2_aber_nur_eins(clock):
    fake_machine.attach_oled(0x3C)
    msg = raises(oled.init, count=2)
    assert "Nur ein OLED" in msg and "0x3D" in msg and "sda2" in msg


def test_count_1_benutzt_nur_eins(clock):
    fake_machine.attach_oled(0x3C)
    b = fake_machine.attach_oled(0x3D)
    assert oled.init(count=1) and oled.count() == 1
    oled.emoji("herz")
    assert lit(b) == 0


def test_falsche_angaben(clock):
    fake_machine.attach_oled(0x3C)
    assert "unbekannt" in raises(oled.init, chip="ST7735")
    assert "64 oder 32" in raises(oled.init, height=48)
    assert "Kein OLED an Adresse 0x3D" in raises(oled.init, address=0x3D)
    assert "sda2 UND scl2" in raises(oled.init, sda2=18)


def test_swap_tauscht_links_rechts(clock):
    a = fake_machine.attach_oled(0x3C)
    b = fake_machine.attach_oled(0x3D)
    oled.init(swap=True)
    oled.rect(0, 0, 10, 10, fill=True)          # links oben
    assert b.pixel(0, 0) == 1 and a.pixel(0, 0) == 0


def test_zweites_oled_an_eigenen_pins(rig):
    fake_machine.attach_oled(0x3C)
    fake_machine.attach_oled(0x3D)
    try:
        assert oled.init(address=0x3C, sda2=18, scl2=19, address2=0x3D)
        d1, d2 = [d for d, _ in oled._s["scr"].displays]
        assert d1.i2c is state.lcd.i2c                     # wie das LCD
        assert d2.i2c is not state.lcd.i2c and d2.i2c.bus == 1    # eigener Bus Nr. 1
    finally:
        oled.deinit()


def test_oled_und_lcd_am_selben_bus(rig):
    a = fake_machine.attach_oled(0x3C)
    try:
        assert oled.init()
        assert oled._s["scr"].displays[0][0].i2c is state.lcd.i2c
        oled.print("OLED")
        lcdlib.print_at(0, 0, "LCD")
        assert rig.screen()[0].startswith("LCD") and lit(a) > 0
    finally:
        oled.deinit()


def test_lcd_nimmt_nicht_das_oled(clock):
    fake_machine.attach_oled(0x3C)
    fake_machine.attach_lcd(20, 4, 0x3F, add=True)
    lcdlib.init(cols=20, rows=4, address=None, sda=21, scl=22)
    try:
        assert state.lcd.address == 0x3F
        assert oled.init() and oled._s["scr"].displays[0][0].address == 0x3C
    finally:
        lcdlib.deinit(clear=False)


# ================================================================ Bild == Glas
def test_bild_stimmt_ueberein_viele_befehle(two):
    rnd = random.Random(7)
    names = list(em.ORDER)
    for i in range(60):
        k = rnd.randrange(8)
        if k == 0:
            oled.print("Zeile {} äöü ♥".format(i), size=rnd.choice((1, 2)))
        elif k == 1:
            oled.print_line(rnd.randrange(8), "Text {}".format(i),
                            align=rnd.choice(("left", "center", "right")))
        elif k == 2:
            oled.emoji(rnd.choice(names), rnd.randrange(-20, 250), rnd.randrange(-20, 60),
                       rnd.choice((8, 16, 24, 32, 48, 64)))
        elif k == 3:
            oled.print_at(rnd.randrange(-10, 250), rnd.randrange(-5, 64), "xy{herz}")
        elif k == 4:
            oled.line(rnd.randrange(256), rnd.randrange(64), rnd.randrange(256), rnd.randrange(64))
        elif k == 5:
            oled.circle(rnd.randrange(256), rnd.randrange(64), rnd.randrange(30),
                        fill=rnd.random() < 0.5)
        elif k == 6:
            oled.rect(rnd.randrange(256), rnd.randrange(64), 30, 20, fill=True, color=0)
        else:
            oled.clear(display=rnd.choice((None, 1, 2)))
    assert same(two)


def test_sh1106(clock):
    a = fake_machine.attach_oled(0x3C, chip="SH1106")
    assert oled.init(chip="SH1106")
    oled.emoji("cool")
    oled.print_line(0, "SH1106 1,3 Zoll")
    oled.pixel(127, 63)
    assert same([a]) and a.pixel(127, 63) == 1


def test_falscher_typ_verschiebt_bild(clock):
    """SH1106 als SSD1306 angesprochen: Bild um 2 Punkte verschoben (wie echt)."""
    a = fake_machine.attach_oled(0x3C, chip="SH1106")
    oled.init()
    oled.pixel(10, 10)
    assert a.pixel(10, 10) == 0 and a.pixel(8, 10) == 1


def test_drehen_180(clock):
    a = fake_machine.attach_oled(0x3C)
    oled.init(flip=True)
    oled.pixel(0, 0)
    assert a.pixel(127, 63) == 1 and a.pixel(0, 0) == 0
    oled.flip(False)
    assert a.pixel(0, 0) == 1


def test_128x32(clock):
    a = fake_machine.attach_oled(0x3C, height=32)
    assert oled.init(height=32) and oled.height() == 32
    oled.emoji("herz")                      # Standardgröße = Höhe = 32
    cols = em.render("herz", 32)
    assert canvas().get_column(48 + 16, 0, 32) == cols[16]
    assert same([a])
    assert "0 bis 3" in raises(oled.print_line, 4, "x")
    assert "zu groß" in raises(oled.scroll_text, "x", size=8)


# ================================================================ Text
def test_schrift_vollstaendig():
    seen = set()
    for c in range(32, 127):
        g = font.glyph(chr(c))
        assert len(g) == 5
        assert all(b < 0x80 for b in g)             # unterste Reihe bleibt frei
        if chr(c) != " ":
            assert any(g), chr(c)
            seen.add(bytes(g))
    assert len(seen) == 94                          # alle Zeichen verschieden
    for ch, g in font.EXTRA.items():
        assert len(g) == 5 and bytes(g) not in seen, ch
        seen.add(bytes(g))
    assert font.glyph("Ω") == font._UNKNOWN and not font.known("Ω")


def test_umlaute_werden_gezeichnet(one):
    oled.print_at(0, 0, "äöüÄÖÜß°€")
    x = 0
    for ch in "äöüÄÖÜß°€":
        for i, b in enumerate(font.glyph(ch)):
            assert canvas().get_column(x + i, 0, 8) == b, ch
        x += 6


def test_text_breite_und_emoji_im_text():
    assert oled.text_width("Hi") == 11
    assert oled.text_width("Hi", 2) == 22
    assert oled.text_width("{herz}") == 8
    assert oled.text_width("a{herz}b") == 5 + 1 + 8 + 1 + 5
    assert oled.text_width("{gibtsnicht}") == 12 * 6 - 1         # bleibt Text
    assert oled.text_width("") == 0


def test_print_rutscht_nach_oben(one):
    for i in range(10):
        oled.print("Zeile {}".format(i))
    rows = ["".join("#" if canvas().get(x, y) else "." for x in range(60)) for y in range(64)]
    ref = oled._cols("Zeile 9", 1)
    assert canvas().get_column(0, 56, 8) == ref[0]          # letzte Zeile unten
    assert canvas().get_column(0, 0, 8) == oled._cols("Zeile 2", 1)[0]
    assert len(rows) == 64


def test_print_bricht_lange_zeilen_um(one):
    oled.print("Das ist ein sehr langer Satz, der nicht in eine Zeile passt")
    assert oled._s["scr"].row == 32                         # vier Zeilen (je 21 Zeichen)
    assert oled._wrap("abc " * 20, 128, 1)[0].rstrip() == ("abc " * 5).rstrip()
    assert all(oled.text_width(l) <= 128 for l in oled._wrap("x" * 100, 128, 1))


def test_print_line_ausrichten_und_loeschen(two):
    a, b = two
    oled.print_line(0, "Hallo", align="right")
    assert lit(a) == 0 and b.pixel(127, 0) == 0 and lit(b, 100, 128) > 0
    oled.print_line(0, "", align="right")
    assert lit(b) == 0
    oled.print_line(1, "Mitte", align="center")
    w = oled.text_width("Mitte")
    assert canvas().get_column((256 - w) // 2, 8, 8) == font.glyph("M")[0]


def test_print_line_nur_auf_einem_oled(two):
    a, b = two
    oled.print_line(0, "rechts", display=2)
    assert lit(a) == 0 and lit(b) > 0
    oled.print_line(0, "links", display=1)
    assert lit(a) > 0
    oled.clear(display=1)
    assert lit(a) == 0 and lit(b) > 0


def test_display_gibt_es_nicht(one):
    assert "nur EIN OLED" in raises(oled.print_line, 0, "x", display=2)
    assert "1 (links) oder 2" not in raises(oled.emoji, "herz", display=3)


def test_print_at_mitte_und_invertiert(one):
    oled.print_at(None, None, "OK", invert=True)
    w = oled.text_width("OK")
    x0 = (128 - w) // 2
    assert canvas().get_column(x0, 28, 8) == font.glyph("O")[0] ^ 0xFF


def test_falsche_werte(one):
    assert "Zeile 8 gibt es nicht" in raises(oled.print_line, 8, "x")
    assert "align" in raises(oled.print_line, 0, "x", align="mitte")
    assert "size muss 1 bis 8" in raises(oled.print, "x", size=0)
    assert "size muss zwischen 8 und 128" in raises(oled.emoji, "herz", size=4)


# ================================================================ Emojis
def test_alle_emojis_in_allen_groessen():
    for n in em.ORDER:
        for s in (8, 12, 16, 24, 32, 48, 64, 100):
            cols = em.render(n, s)
            assert len(cols) == s
            assert all(0 <= c < (1 << s) for c in cols)
            assert sum(bin(c).count("1") for c in cols) > s // 2, (n, s)


def test_emojis_sind_verschieden():
    bilder = {}
    for n in em.ORDER:
        key = tuple(em.render(n, 32))
        assert key not in bilder, (n, bilder.get(key))
        bilder[key] = n


def test_mindestens_zehn_smileys_und_herz():
    assert len(em.SMILEYS) >= 10
    for n in ("glücklich", "mittel", "traurig", "zwinkern", "herz", "stern"):
        assert n in em.ORDER


def test_namen_und_umschreibungen():
    assert em.norm("Glücklich") == "glücklich"
    assert em.norm("gluecklich") == "glücklich"
    assert em.norm("Ueberrascht") == "überrascht"
    assert em.norm("schlecht") == "traurig" and em.norm("neutral") == "mittel"
    assert em.norm("Daumen hoch") == "daumen_hoch"
    for alias, ziel in em.ALIASES.items():
        assert ziel in em.ALL, alias


def test_unbekanntes_emoji(one):
    msg = raises(oled.emoji, "glücklch")
    assert "gibt es nicht" in msg and "glücklich" in msg and "oled.emojis()" in msg


def test_emoji_in_der_mitte_ueber_beide_oleds(two):
    a, b = two
    oled.emoji("herz")
    assert lit(a, 0, 96) == 0 and lit(b, 32, 128) == 0
    assert lit(a, 96, 128) > 200 and lit(b, 0, 32) > 200
    for y in range(64):                      # genau spiegelgleich an der Mitte
        for k in range(32):
            assert a.pixel(127 - k, y) == b.pixel(k, y)


def test_emoji_symmetrisch():
    for n in ("glücklich", "mittel", "traurig", "überrascht", "tot", "herz", "stern", "kreuz"):
        cols = em.render(n, 32)
        assert cols == cols[::-1], n


def test_emoji_position_und_groesse(one):
    oled.emoji("herz", x=0, y=0, size=16)
    cols = em.render("herz", 16)
    for x in range(16):
        assert canvas().get_column(x, 0, 16) == cols[x]
    assert canvas().get_column(16, 0, 16) == 0


def test_emoji_display_mitte(two):
    a, b = two
    oled.emoji("stern", display=2, size=32)
    assert lit(a) == 0
    assert lit(b, 0, 48) == 0 and lit(b, 48, 80) > 0 and lit(b, 80, 128) == 0


def test_emoji_ueberschreibt_altes(two):
    oled.emoji("lachen")
    oled.emoji("traurig")
    cols = em.render("traurig", 64)
    for x in range(64):
        assert canvas().get_column(96 + x, 0, 64) == cols[x]


def test_emojis_liste(capsys):
    names = oled.emojis()
    out = capsys.readouterr().out
    assert names == list(em.ORDER) and "glücklich" in out and "herz" in out
    assert oled.emojis(show=False) == names and capsys.readouterr().out == ""


def test_emoji_demo(two):
    assert oled.emoji_demo(pause_ms=10, names=["herz", "zwinkern"])
    assert same(two)


# ================================================================ Lauftext
def test_lauftext_ueber_beide_oleds(two, monkeypatch):
    a, b = two
    frames = []
    scr = oled._s["scr"]
    orig = scr.show

    def show():
        ok = orig()
        frames.append((lit(a), lit(b)))
        return ok
    monkeypatch.setattr(scr, "show", show)
    oled.scroll_text("Hallo {herz}", size=2, step=4)
    n = oled.text_width("Hallo {herz}", 2)
    assert len(frames) == (256 + n + 3) // 4 + 1
    assert frames[1][0] == 0 and frames[1][1] > 0           # kommt rechts herein
    assert any(fa > 0 and fb > 0 for fa, fb in frames)      # über die Mitte
    assert frames[-1] == (0, 0)                             # links hinaus
    assert same(two)


def test_lauftext_wartet_und_ton_laeuft_weiter(one, clock):
    calls = []
    state.buttons.hooks.append(lambda now: calls.append(now))
    try:
        t0 = clock.t
        oled.scroll_text("abc", size=1, speed_ms=20, step=8)
        frames = (128 + oled.text_width("abc") + 7) // 8
        assert clock.t - t0 >= frames * 20
        assert len(calls) >= frames
    finally:
        state.buttons.hooks[:] = []


def test_lauftext_oben_und_feste_zeile(two):
    oled.print_line(0, "fest")
    fest = [canvas().get_column(x, 0, 8) for x in range(30)]
    oled.scroll_text("unten", y=40, size=2, step=16, loops=2)
    assert [canvas().get_column(x, 0, 8) for x in range(30)] == fest


def test_lauftext_deutscher_name():
    assert oled.lauftext is oled.scroll_text


# ================================================================ Übertragung
def test_nur_aenderungen_werden_gesendet(two):
    a, b = two
    oled.emoji("herz")
    n = a.data_bytes + b.data_bytes
    oled.emoji("herz")                           # gleiches Bild: nichts senden
    assert a.data_bytes + b.data_bytes == n
    oled.pixel(0, 0)                             # ein Punkt: ein Byte
    assert a.data_bytes + b.data_bytes == n + 1


def test_auto_show_aus(two):
    a, b = two
    oled.auto_show(False)
    oled.print("unsichtbar")
    assert lit(a) == 0
    oled.show()
    assert lit(a) > 0
    oled.auto_show(True)


def test_stoerung_wird_einmal_gemeldet(one, capsys):
    one.fail_next = 1
    oled.print("x")
    assert "antwortet nicht" in capsys.readouterr().out
    oled.print("y")                              # klappt wieder
    assert capsys.readouterr().out == ""


def test_einstellungen(two):
    a, b = two
    oled.contrast(10)
    assert a.contrast == 10 and b.contrast == 10
    oled.contrast(999)
    assert a.contrast == 255
    oled.invert()
    oled.pixel(5, 5)
    assert a.pixel(0, 0) == 1 and a.pixel(5, 5) == 0
    oled.invert(False)
    oled.off()
    assert not a.on and a.pixel(5, 5) == 0
    oled.on()
    assert a.pixel(5, 5) == 1


def test_formen(one):
    oled.rect(10, 10, 20, 10)
    assert oled.get_pixel(10, 10) and oled.get_pixel(29, 19) and not oled.get_pixel(15, 15)
    oled.circle(64, 32, 10, fill=True)
    assert oled.get_pixel(64, 32) and oled.get_pixel(64, 42) and not oled.get_pixel(64, 43)
    oled.line(0, 63, 127, 0)
    assert oled.get_pixel(0, 63) and oled.get_pixel(127, 0)
    assert same([one])


# ================================================================ Beispiele / Simulator
def test_braille_und_png(two, tmp_path):
    from tools import oled_bild
    oled.emoji("herz")
    txt = oled_bild.braille(two)
    assert txt.count("\n") == 64 // 4 + 1 and "⣿" in txt
    p = tmp_path / "o.png"
    oled_bild.png(str(p), two)
    assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_emoji_daten_aktuell_und_klein():
    """emoji_data.py ist aus tools/emoji_quelle.py erzeugt und kompakt (RAM auf dem ESP32)."""
    import subprocess
    import sys
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = subprocess.run([sys.executable, os.path.join(root, "tools", "emoji_quelle.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    from lcdlib.oled import emoji_data
    assert all(isinstance(v, bytes) for v in emoji_data.ALL.values())
    assert sum(len(v) for v in emoji_data.ALL.values()) < 6000


def test_emoji_bild_aktuell():
    import subprocess
    import sys
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = subprocess.run([sys.executable, os.path.join(root, "tools", "oled_bild.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


# ================================================================ Bewegung + Animationen
def punkte(cv, x0, x1, y0=0, y1=None):
    """Anzahl leuchtender Punkte im Bereich."""
    y1 = cv.h if y1 is None else y1
    return sum(cv.get(x, y) for x in range(x0, x1) for y in range(y0, y1))


def test_alle_animationen_laufen_auf_zwei_oleds(two):
    names = oled.animationen(show=False)
    assert {"blinzeln", "zwinkern", "kneifen", "weinen", "lachen", "herz"} <= set(names)
    for n in names:
        assert oled.animation(n) is True, n
        assert same(two)
    oled.clear()


@pytest.mark.parametrize("n", ["weinen", "kneifen", "blinzeln", "herz", "nicken", "wütend"])
def test_animation_auf_einem_oled_und_display(one, n):
    assert oled.animation(n, mal=2, size=32) is True
    assert same([one])


def test_animation_display_2_zeichnet_nur_rechts(two):
    oled.animation("weinen", display=2)
    cv = canvas()
    assert punkte(cv, 0, 128) == 0 and punkte(cv, 128, 256) > 500


def test_animation_wartet_und_tempo(two, clock):
    t0 = clock.t
    oled.animation("zwinkern")
    dauer = clock.t - t0
    assert dauer >= sum(s[1] for s in em.ANIMATIONS["zwinkern"])
    t0 = clock.t
    oled.animation("zwinkern", tempo=200)
    assert clock.t - t0 < dauer


def test_animation_endet_mit_letztem_bild(two):
    oled.animation("weinen")
    cv = canvas()
    bild = [cv.get(x, y) for x in range(256) for y in range(64)]
    oled.clear()
    last = em.ANIMATIONS["weinen"][-1]
    steps = em.ANIMATIONS["weinen"]
    pad = max(abs(s[3]) for s in steps)
    size = int(64 * 100 / (100 + 2 * pad))
    oled.emoji(last[0], size=size)
    assert bild == [cv.get(x, y) for x in range(256) for y in range(64)]


def test_weinen_traene_bewegt_sich(two):
    """Die drei Tränen-Bilder sind verschieden (die Träne läuft nach unten)."""
    bilder = [tuple(em.render(n, 64)) for n in ("_träne1", "_träne2", "_träne3")]
    assert len(set(bilder)) == 3


def test_kneifen_ist_auch_ein_emoji(two):
    assert "kneifen" in oled.emojis(show=False)
    assert oled.emoji("kneifen") is True


def test_animation_namen_und_aliase(two, capsys):
    assert oled.animation("herzschlag") is True
    assert oled.animation("Augen kneifen") is True
    assert oled.animation("Ueberrascht") is True
    assert oled.animation("weinn") is False
    out = capsys.readouterr().out
    assert "OLED-FEHLER" in out and "weinen" in out


def test_animation_falsche_werte(two, capsys):
    assert oled.animation("weinen", mal="oft") is False
    assert oled.animation("weinen", mal=0) is False
    assert oled.animation("weinen", size=3) is False
    assert oled.animation("weinen", display=3) is False
    assert oled.animation("weinen", tempo=0) is False
    assert capsys.readouterr().out.count("OLED-FEHLER") == 5


def test_animationen_verdecken_text_daneben_nicht(two):
    oled.print_at(0, 0, "A")
    oled.animation("weinen", size=32)
    assert canvas().get(0, 0) or canvas().get(1, 1) or punkte(canvas(), 0, 8, 0, 8) > 0


@pytest.mark.parametrize("richtung", ["rechts", "links", "hoch", "runter", "Right", "unten"])
def test_emoji_lauf_alle_richtungen(two, richtung):
    assert oled.emoji_lauf("herz", richtung=richtung, size=32, step=8) is True
    assert same(two)
    assert punkte(canvas(), 0, 256) == 0          # ganz hinausgelaufen


def test_emoji_lauf_geht_ueber_beide_oleds(two):
    seen = set()
    show = oled._s["scr"].show

    def spy():
        cv = canvas()
        if punkte(cv, 0, 128) and not punkte(cv, 128, 256):
            seen.add("links")
        if punkte(cv, 128, 256) and not punkte(cv, 0, 128):
            seen.add("rechts")
        if punkte(cv, 120, 128) and punkte(cv, 128, 136):
            seen.add("mitte")
        return show()
    oled._s["scr"].show = spy
    try:
        oled.emoji_lauf("glücklich", size=48, step=4)
    finally:
        oled._s["scr"].show = show
    assert seen == {"links", "rechts", "mitte"}


def test_emoji_lauf_fehler(two, capsys):
    assert oled.emoji_lauf("hertz") is False
    assert "herz" in capsys.readouterr().out
    assert oled.emoji_lauf("herz", richtung="schräg") is False
    assert "richtung" in capsys.readouterr().out
    assert oled.emoji_lauf("herz", size=100) is False
    assert oled.emoji_lauf("herz", step=0) is False


@pytest.mark.parametrize("richtung", ["hoch", "runter", "rechts", "links"])
def test_lauftext_richtungen(two, richtung):
    assert oled.scroll_text("Hallo {herz} Welt", richtung=richtung, step=8) is True
    assert same(two)
    assert punkte(canvas(), 0, 256) == 0


def test_lauftext_hoch_mehrere_zeilen_ein_oled(one):
    text = "Das ist ein langer Abspann mit vielen Wörtern"
    assert oled.scroll_text(text, size=1, richtung="hoch", step=4) is True
    assert same([one])


def test_hin_und_her(two, clock):
    assert oled.hin_und_her("Hi {herz}", mal=1, step=16) is True
    cv = canvas()
    assert punkte(cv, 0, 40) > 0                    # endet wieder links
    assert oled.hin_und_her("Ein sehr sehr langer Text der nicht passt", mal=1,
                            step=32, size=2) is True
    assert same(two)


def test_huepfen_und_wackeln(two):
    assert oled.huepfen("glücklich", mal=2) is True
    assert same(two)
    assert oled.huepfen("herz", hoehe=20, size=32) is True
    assert oled.wackeln("wütend", mal=2) is True
    assert same(two)


def test_huepfen_fehler(two, capsys):
    assert oled.huepfen("hertz") is False
    assert oled.huepfen("herz", hoehe="hoch") is False
    assert oled.huepfen("herz", size=500) is False
    assert oled.wackeln("herz", mal=-1) is False


def test_blinken(two, clock):
    t0 = clock.t
    assert oled.blinken(mal=2, ms=100) is True
    assert clock.t - t0 >= 400
    assert oled.blinken(mal="x") is False


def test_alle_frames_gerendert_in_allen_groessen(clock):
    for steps in em.ANIMATIONS.values():
        for bild, ms, dx, dy, g in steps:
            for size in (8, 16, 32, 64):
                cols = em.render(bild, size)
                assert cols is not None and len(cols) == size
                assert any(cols)


def test_animationen_ohne_oled_melden_einmal(clock, capsys):
    assert oled.animation("weinen") is False
    assert oled.emoji_lauf("herz") is False
    out = capsys.readouterr().out
    assert out.count("OLED-FEHLER") == 1
