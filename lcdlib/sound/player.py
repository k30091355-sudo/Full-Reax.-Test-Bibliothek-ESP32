# lcdlib/sound/player.py
# Tonausgabe am ESP32 über zwei Wege:
#
#   PWM  ein GPIO erzeugt eine Rechteckschwingung. Für Piezo-Summer oder
#        einen Lautsprecher über Transistor / kleinen Verstärker (PAM8403).
#        Töne und Melodien, keine WAV-Dateien.
#   I2S  digitaler Ton an ein Verstärkermodul (z. B. MAX98357A) mit normalem
#        Lautsprecher. Sinustöne, Melodien und WAV-Dateien.
#
# Melodien laufen auf Wunsch im Hintergrund: Bei jedem Einlesen der Tasten
# (Menüs, lcdlib.update(), lcdlib.sleep_ms() ...) wird weitergespielt.

import math

from ..utils import timing

try:
    from array import array
except ImportError:          # pragma: no cover
    array = None


# ====================================================================== PWM
class PWMOut:
    kind = "pwm"

    def __init__(self, pin):
        from machine import Pin, PWM
        self.pin = pin
        self.pwm = PWM(Pin(pin), freq=1000, duty_u16=0)
        self.hz = 0

    def tone(self, hz, volume):
        """Ton starten (hz=0 oder volume=0: Stille). Läuft bis zum nächsten Aufruf."""
        if hz <= 0 or volume <= 0:
            self.pwm.duty_u16(0)
            self.hz = 0
            return
        hz = max(20, min(20000, int(hz)))
        if hz != self.hz:
            self.pwm.freq(hz)
            self.hz = hz
        # 50 % Tastverhältnis ist am lautesten; kleiner = leiser
        self.pwm.duty_u16(int(32768 * (volume / 10) ** 2))

    def off(self):
        self.tone(0, 0)

    def deinit(self):
        try:
            self.pwm.duty_u16(0)
            self.pwm.deinit()
        except Exception:
            pass


# ====================================================================== I2S
class I2SOut:
    kind = "i2s"
    RATE = 16000            # Abtastrate für Töne (Hz)

    def __init__(self, bclk, lrc, din, i2s_id=0, ibuf=20000):
        from machine import I2S, Pin
        self.I2S = I2S
        self.Pin = Pin
        self.pins = (bclk, lrc, din)
        self.i2s_id = i2s_id
        self.ibuf = ibuf
        self.i2s = None
        self.fmt = None
        self.open(self.RATE, 16, 1)

    def open(self, rate, bits, channels):
        """I2S mit passendem Format (neu) starten."""
        if self.fmt == (rate, bits, channels):
            return
        if self.i2s is not None:
            self.i2s.deinit()
        I2S = self.I2S
        bclk, lrc, din = self.pins
        self.i2s = I2S(self.i2s_id, sck=self.Pin(bclk), ws=self.Pin(lrc), sd=self.Pin(din),
                       mode=I2S.TX, bits=bits,
                       format=I2S.STEREO if channels == 2 else I2S.MONO,
                       rate=rate, ibuf=self.ibuf)
        self.fmt = (rate, bits, channels)

    def bytes_per_ms(self):
        rate, bits, ch = self.fmt
        return rate * (bits // 8) * ch / 1000

    def write(self, buf):
        self.i2s.write(buf)

    def shift(self, buf, bits, shift):
        """Lautstärke: Werte um 'shift' Bit verschieben (-1 = halb so laut)."""
        if shift and hasattr(self.I2S, "shift"):
            self.I2S.shift(buf=buf, bits=bits, shift=shift)

    def off(self):
        """Sofort still: Puffer verwerfen (I2S neu starten)."""
        if self.fmt is not None:
            fmt = self.fmt
            self.deinit()
            self.open(*fmt)

    def deinit(self):
        if self.i2s is not None:
            try:
                self.i2s.deinit()
            except Exception:
                pass
            self.i2s = None
            self.fmt = None


def _period(hz, rate, amp):
    """Eine (oder wenige) Sinusperioden als Bytes, so gewählt, dass sich
    der Block fast ohne Sprung wiederholen lässt."""
    best_k, best_err = 1, 1.0
    k = 1
    while k <= 16 and k * rate / hz <= 400:
        n = k * rate / hz
        err = abs(n - round(n)) / k
        if err < best_err:
            best_k, best_err = k, err
        k += 1
    n = max(2, int(round(best_k * rate / hz)))
    a = array("h", [0] * n)
    step = 2 * math.pi * best_k / n
    for i in range(n):
        a[i] = int(amp * math.sin(step * i))
    return bytes(a)


def tone_chunks(seq, rate, amp, chunk=1024):
    """Melodie [(Hz, ms), ...] -> Byte-Blöcke (16 Bit mono) für I2S."""
    zero = bytes(chunk)
    for hz, ms in seq:
        need = int(rate * ms / 1000) * 2        # Bytes
        if hz <= 0 or amp <= 0:
            while need > 0:
                n = min(need, chunk)
                yield zero[:n]
                need -= n
            continue
        p = _period(hz, rate, amp)
        rep = p * max(1, chunk // len(p))
        mv = memoryview(rep)
        while need > 0:
            n = min(need, len(rep))
            yield mv[:n]
            need -= n


# =================================================================== Player
class Player:
    """Spielt Tonfolgen über PWM oder I2S, blockierend oder im Hintergrund."""

    AHEAD_MS = 100          # I2S: so weit im Voraus Daten schreiben
    GAP = 10                # Melodien: 1/10 jeder Note als kurze Pause

    def __init__(self, out, volume=7):
        self.out = out
        self.vol = volume
        self.muted = False
        self._reset()

    def _reset(self):
        self.seq = []
        self.idx = 0
        self.until = None
        self.loop = False
        self.kind = None            # "melody", "effect", "tone", "wav"
        self.stream = None
        self.start_t = 0
        self.written = 0
        self.end_t = None
        self.wav_file = None

    # ------------------------------------------------------ Zustand
    def volume(self):
        return 0 if self.muted else self.vol

    def is_playing(self):
        return self.kind is not None

    def stop(self):
        """Sofort aufhören."""
        if self.kind is not None:
            self.out.off()
        self._finish()

    def _finish(self):
        if self.wav_file is not None:
            try:
                self.wav_file.close()
            except Exception:
                pass
        if self.out.kind == "pwm":
            self.out.off()
        self._reset()

    # ------------------------------------------------------ Abspielen
    def play(self, seq, kind="melody", wait=False, loop=False, gap=True):
        self.stop()
        if gap and kind == "melody":
            seq = self._articulate(seq)
        if not seq:
            return
        self.kind = kind
        self.loop = loop and not wait
        self.seq = seq
        if self.out.kind == "pwm":
            self.idx = -1
            self._next_pwm(timing.ticks_ms())
        else:
            self.out.open(self.out.RATE, 16, 1)
            self._start_stream(tone_chunks(seq, self.out.RATE, self._amp()))
        if wait:
            self.wait()

    def play_stream(self, stream, kind="wav", wait=False):
        """I2S: beliebige Byte-Blöcke abspielen (WAV)."""
        self.stop()
        self.kind = kind
        self._start_stream(stream)
        if wait:
            self.wait()

    def tone(self, hz, ms=None):
        """Dauerton (ms=None) oder Ton mit Länge."""
        if ms is not None:
            self.play([(hz, ms)], kind="tone")
            return
        self.stop()
        self.kind = "tone"
        if self.out.kind == "pwm":
            self.out.tone(hz, self.volume())
        else:
            # Dauerton über I2S: immer wieder derselbe Block
            self.out.open(self.out.RATE, 16, 1)
            per = [(hz, 1000)]

            def endless():
                while True:
                    for c in tone_chunks(per, self.out.RATE, self._amp()):
                        yield c
            self._start_stream(endless())

    def wait(self):
        """Blockierend warten, bis alles gespielt ist."""
        while self.kind is not None:
            self.update(timing.ticks_ms(), ahead_ms=1000)
            if self.kind is None:
                break
            timing.sleep_ms(5)

    # ------------------------------------------------------ Hintergrund
    def update(self, now=None, ahead_ms=None):
        if self.kind is None:
            return
        if now is None:
            now = timing.ticks_ms()
        if self.out.kind == "pwm":
            if self.until is not None and timing.ticks_diff(now, self.until) >= 0:
                self._next_pwm(now)
        else:
            self._pump(now, self.AHEAD_MS if ahead_ms is None else ahead_ms)

    # ------------------------------------------------------ intern
    def _articulate(self, seq):
        out = []
        for hz, ms in seq:
            if hz > 0 and ms >= 40:
                g = ms // self.GAP
                out.append((hz, ms - g))
                out.append((0, g))
            else:
                out.append((hz, ms))
        return out

    def _amp(self):
        v = self.volume()
        return int(32000 * (v / 10) ** 2)

    def _next_pwm(self, now):
        self.idx += 1
        if self.idx >= len(self.seq):
            if self.loop and self.seq:
                self.idx = 0
            else:
                self._finish()
                return
        hz, ms = self.seq[self.idx]
        self.out.tone(hz, self.volume())
        start = now if self.until is None else self.until
        self.until = start + ms

    def _start_stream(self, stream):
        self.stream = stream
        self.start_t = timing.ticks_ms()
        self.written = 0
        self.end_t = None
        # sofort die ersten Daten schreiben – sonst beginnt der Ton erst beim
        # nächsten Einlesen der Tasten (hörbare Verzögerung)
        self._pump(self.start_t, self.AHEAD_MS)

    def _pump(self, now, ahead_ms):
        out = self.out
        if self.end_t is not None:
            if timing.ticks_diff(now, self.end_t) >= 0:
                if self.loop and self.seq:
                    self._start_stream(tone_chunks(self.seq, out.RATE, self._amp()))
                else:
                    self._finish()
            return
        bpms = out.bytes_per_ms()
        # nie mehr vorausschreiben, als in den I2S-Puffer passt – sonst
        # wartet write() und das Menü würde kurz hängen
        ahead = min(ahead_ms * bpms, out.ibuf * 3 // 4)
        target = timing.ticks_diff(now, self.start_t) * bpms + ahead
        while self.written < target:
            try:
                chunk = next(self.stream)
            except StopIteration:
                # kurz Stille nachschieben, damit nichts nachklingt
                tail = bytes(int(20 * bpms) // 2 * 2)
                out.write(tail)
                self.written += len(tail)
                self.end_t = self.start_t + int(self.written / bpms)
                return
            out.write(chunk)
            self.written += len(chunk)
