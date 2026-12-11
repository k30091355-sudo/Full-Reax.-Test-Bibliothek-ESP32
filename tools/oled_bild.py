#!/usr/bin/env python3
"""
oled_bild.py – Bilder von OLEDs (Emulator) und die Emoji-Übersicht.

    python tools/oled_bild.py            -> docs/bilder/oled_*.svg neu zeichnen
    python tools/oled_bild.py --check    -> nur prüfen, ob das Bild aktuell ist

Wird auch vom Simulator benutzt: OLEDs im Terminal (Braille-Punkte) und als PNG.
"""

import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


# Braille: je Zeichen 2 Punkte breit, 4 Punkte hoch
_DOTS = ((0, 0, 0x01), (0, 1, 0x02), (0, 2, 0x04), (1, 0, 0x08), (1, 1, 0x10), (1, 2, 0x20),
         (0, 3, 0x40), (1, 3, 0x80))


def braille(emus):
    """OLEDs nebeneinander als Text (Braille-Punkte) mit Rahmen."""
    blocks = []
    for e in emus:
        rows = []
        for y in range(0, e.height, 4):
            s = ""
            for x in range(0, e.width, 2):
                v = 0
                for dx, dy, bit in _DOTS:
                    if e.pixel(x + dx, y + dy):
                        v |= bit
                s += chr(0x2800 + v)
            rows.append(s)
        w = e.width // 2
        blocks.append(["┌" + "─" * w + "┐"] + ["│" + r + "│" for r in rows] + ["└" + "─" * w + "┘"])
    h = max(len(b) for b in blocks)
    return "\n".join(" ".join(b[i] if i < len(b) else "" for b in blocks) for i in range(h))


def png(path, emus, scale=4, gap=6):
    """OLEDs nebeneinander als PNG speichern (ohne Zusatzprogramme)."""
    W = (sum(e.width for e in emus) + gap * (len(emus) - 1) + 8) * scale
    H = (max(e.height for e in emus) + 8) * scale
    rows = [bytearray(b"\x14\x14\x18" * W) for _ in range(H)]
    ox = 4 * scale
    for e in emus:
        for y in range(e.height):
            for x in range(e.width):
                lit = e.pixel(x, y)
                for b in range(scale):
                    row = rows[(4 + y) * scale + b]
                    for a in range(scale):
                        i = (ox + x * scale + a) * 3
                        if lit:
                            edge = a == scale - 1 or b == scale - 1
                            row[i:i + 3] = b"\x3c\x6e\x8c" if edge and scale > 2 else b"\x82\xd7\xff"
                        else:
                            row[i:i + 3] = b"\x00\x00\x00"
        ox += (e.width + gap) * scale
    raw = b"".join(b"\x00" + bytes(r) for r in rows)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def emoji_svg(size=32, per_row=6, cell=4):
    """Übersicht aller Emojis mit Namen (so, wie sie auf dem OLED aussehen)."""
    from lcdlib.oled import emoji_draw as em
    names = list(em.ORDER)
    box = size * cell
    cw, ch = box + 60, box + 46
    rows = (len(names) + per_row - 1) // per_row
    W, H = per_row * cw + 20, rows * ch + 20
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="{}" height="{}" viewBox="0 0 {} {}">'
           .format(W, H, W, H),
           '<rect width="{}" height="{}" fill="#14141a"/>'.format(W, H)]
    for i, n in enumerate(names):
        x0 = 10 + (i % per_row) * cw + 30
        y0 = 10 + (i // per_row) * ch + 8
        out.append('<rect x="{}" y="{}" width="{}" height="{}" fill="#000"/>'.format(
            x0 - 4, y0 - 4, box + 8, box + 8))
        cols = em.render(n, size)
        d = []
        for x, bits in enumerate(cols):
            y = 0
            while y < size:
                if (bits >> y) & 1:
                    y1 = y
                    while y1 + 1 < size and (bits >> (y1 + 1)) & 1:
                        y1 += 1
                    d.append("M{} {}h{}v{}h-{}z".format(x0 + x * cell, y0 + y * cell, cell,
                                                        (y1 - y + 1) * cell, cell))
                    y = y1 + 1
                else:
                    y += 1
        out.append('<path fill="#82d7ff" d="{}"/>'.format("".join(d)))
        out.append('<text x="{}" y="{}" fill="#e6edf3" font-family="Consolas, monospace" '
                   'font-size="15" text-anchor="middle">{}</text>'.format(
                       x0 + box // 2, y0 + box + 26, n))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def emus_svg(emus, gap=10, cell=3):
    """OLEDs nebeneinander als SVG (so, wie man sie auf dem Glas sieht)."""
    W = sum(e.width for e in emus) * cell + gap * cell * (len(emus) - 1) + 16 * cell
    H = max(e.height for e in emus) * cell + 16 * cell
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="{}" height="{}" viewBox="0 0 {} {}">'
           .format(W, H, W, H), '<rect width="{}" height="{}" rx="12" fill="#1e3a5f"/>'.format(W, H)]
    ox = 8 * cell
    for e in emus:
        out.append('<rect x="{}" y="{}" width="{}" height="{}" fill="#000"/>'.format(
            ox - 2 * cell, 6 * cell, (e.width + 4) * cell, (e.height + 4) * cell))
        d = []
        for x in range(e.width):
            y = 0
            while y < e.height:
                if e.pixel(x, y):
                    y1 = y
                    while y1 + 1 < e.height and e.pixel(x, y1 + 1):
                        y1 += 1
                    d.append("M{} {}h{}v{}h-{}z".format(ox + x * cell, 8 * cell + y * cell, cell,
                                                        (y1 - y + 1) * cell, cell))
                    y = y1 + 1
                else:
                    y += 1
        out.append('<path fill="#82d7ff" d="{}"/>'.format("".join(d)))
        ox += (e.width + gap) * cell
    out.append("</svg>")
    return "\n".join(out) + "\n"


def pair_svg():
    """Zwei OLEDs nebeneinander: Emoji genau über der Mitte, Text links und rechts."""
    from tools import fake_machine
    sys.modules["machine"] = fake_machine
    from lcdlib import oled
    saved = dict(fake_machine._I2CBase.devices)
    fake_machine._I2CBase.devices = {}
    try:
        a, b = fake_machine.attach_oled(0x3C), fake_machine.attach_oled(0x3D)
        oled.init()
        oled.print_at(4, 4, "links")
        oled.print_at(4, 52, "0x3C")
        oled.print_at(220, 4, "rechts")
        oled.print_at(228, 52, "0x3D")
        oled.emoji("glücklich")
        return emus_svg([a, b])
    finally:
        oled.deinit()
        fake_machine._I2CBase.devices = saved


def anim_svg(size=40, cell=3):
    """Alle Animationen: jede Zeile ein Name, daneben die Bilder nacheinander."""
    from lcdlib.oled import emoji_draw as em
    names = list(em.ANIMATIONS)
    box = size * cell
    most = max(len(em.ANIMATIONS[n]) for n in names)
    lw, cw, ch = 150, box + 16, box + 16
    W, H = lw + most * cw + 10, len(names) * ch + 10
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="{}" height="{}" viewBox="0 0 {} {}">'
           .format(W, H, W, H),
           '<rect width="{}" height="{}" fill="#14141a"/>'.format(W, H)]
    for r, n in enumerate(names):
        y0 = 8 + r * ch + 4
        out.append('<text x="10" y="{}" fill="#e6edf3" font-family="Consolas, monospace" '
                   'font-size="16">{}</text>'.format(y0 + box // 2 + 5, n))
        for c, (bild, ms, dx, dy, g) in enumerate(em.ANIMATIONS[n]):
            x0 = lw + c * cw
            out.append('<rect x="{}" y="{}" width="{}" height="{}" fill="#000"/>'.format(
                x0 - 4, y0 - 4, box + 8, box + 8))
            s2 = max(8, size * g // 100)
            ox = x0 + ((size - s2) // 2 + size * dx // 100) * cell
            oy = y0 + ((size - s2) // 2 + size * dy // 100) * cell
            d = []
            for x, bits in enumerate(em.render(bild, s2)):
                y = 0
                while y < s2:
                    if (bits >> y) & 1:
                        y1 = y
                        while y1 + 1 < s2 and (bits >> (y1 + 1)) & 1:
                            y1 += 1
                        d.append("M{} {}h{}v{}h-{}z".format(ox + x * cell, oy + y * cell, cell,
                                                            (y1 - y + 1) * cell, cell))
                        y = y1 + 1
                    else:
                        y += 1
            out.append('<path fill="#82d7ff" d="{}"/>'.format("".join(d)))
            out.append('<text x="{}" y="{}" fill="#8b949e" font-family="Consolas, monospace" '
                       'font-size="11" text-anchor="end">{} ms</text>'.format(
                           x0 + box + 2, y0 + box + 2, ms))
    out.append("</svg>")
    return "\n".join(out) + "\n"


FILES = {"oled_emojis.svg": emoji_svg, "oled_mitte.svg": pair_svg,
         "oled_animationen.svg": anim_svg}


def main():
    bad = []
    for name, fn in FILES.items():
        path = os.path.join(ROOT, "docs", "bilder", name)
        text = fn()
        if "--check" in sys.argv:
            old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
            if old != text:
                bad.append(name)
            continue
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print("geschrieben:", os.path.relpath(path, ROOT))
    if "--check" in sys.argv:
        if bad:
            print("veraltet: {} – python tools/oled_bild.py".format(", ".join(bad)))
            sys.exit(1)
        print("OLED-Bilder sind aktuell.")


if __name__ == "__main__":
    main()
