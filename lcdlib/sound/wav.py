# lcdlib/sound/wav.py
# WAV-Dateien lesen (unkomprimiertes PCM, 8 oder 16 Bit, mono oder stereo).
# Die Datei wird stückweise gelesen – auch lange Dateien passen so in den
# kleinen Speicher des ESP32.

import struct

try:
    from array import array
except ImportError:          # pragma: no cover
    array = None


class WavInfo:
    def __init__(self, rate, bits, channels, data_start, data_len):
        self.rate = rate
        self.bits = bits
        self.channels = channels
        self.data_start = data_start
        self.data_len = data_len

    def seconds(self):
        return self.data_len / (self.rate * self.channels * (self.bits // 8))


def read_header(f):
    """Kopf einer geöffneten WAV-Datei lesen. Wirft ValueError mit Grund."""
    head = f.read(12)
    if len(head) < 12 or head[0:4] != b"RIFF" or head[8:12] != b"WAVE":
        raise ValueError("keine WAV-Datei")
    fmt = None
    pos = 12
    while True:
        ch = f.read(8)
        if len(ch) < 8:
            raise ValueError("kein Tonteil (data) gefunden")
        cid = ch[0:4]
        size = struct.unpack("<I", ch[4:8])[0]
        pos += 8
        if cid == b"fmt ":
            body = f.read(size)
            audio, channels, rate = struct.unpack("<HHI", body[0:8])
            bits = struct.unpack("<H", body[14:16])[0]
            if audio not in (1, 0xFFFE):
                raise ValueError("komprimiert (nur unkomprimiertes PCM geht)")
            if bits not in (8, 16):
                raise ValueError("{} Bit (nur 8 oder 16 Bit gehen)".format(bits))
            if channels not in (1, 2):
                raise ValueError("{} Kanäle (nur mono oder stereo)".format(channels))
            fmt = (rate, bits, channels)
        elif cid == b"data":
            if fmt is None:
                raise ValueError("Format (fmt) fehlt")
            return WavInfo(fmt[0], fmt[1], fmt[2], pos, size)
        else:
            f.seek(size + (size & 1), 1)     # unbekannten Teil überspringen
        pos += size + (size & 1)


def to16(buf, n, gain):
    """8-Bit-Werte (0..255) -> 16-Bit-Bytes, gain 0..256 = Lautstärke."""
    a = array("h", [0] * n)
    for i in range(n):
        a[i] = ((buf[i] - 128) * gain)
    return bytes(a)


def chunks(f, info, shift_fn, shift, gain8, chunk=2048):
    """Byte-Blöcke für I2S. 8-Bit-Dateien werden auf 16 Bit umgerechnet."""
    left = info.data_len
    buf = bytearray(chunk)
    mv = memoryview(buf)
    while left > 0:
        n = f.readinto(mv[:min(chunk, left)])
        if not n:
            break
        left -= n
        if info.bits == 8:
            yield to16(buf, n, gain8)
        else:
            n -= n % 2
            if shift:
                out = bytearray(mv[:n])
                shift_fn(out, 16, shift)
                yield out
            else:
                yield bytes(mv[:n])
