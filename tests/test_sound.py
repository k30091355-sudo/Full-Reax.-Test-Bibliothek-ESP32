# Ton: Noten, PWM, I2S, WAV, Hintergrund-Wiedergabe, Tastenklicks.
import array
import math
import os
import struct

import pytest

import lcdlib
from lcdlib import sound, state
from lcdlib.core.errors import LCDError, set_error_mode
from lcdlib.sound import notes
from tools import fake_machine
from tools.fake_machine import PWM


@pytest.fixture
def snd(rig):
    yield rig
    sound.deinit()
    set_error_mode("print")


def raises(fn, *a, **k):
    set_error_mode("raise")
    try:
        with pytest.raises(LCDError) as e:
            fn(*a, **k)
        return str(e.value)
    finally:
        set_error_mode("print")


def i2s():
    return [i for i in fake_machine.I2S.instances if not i.deinited][-1]


def samples(data):
    a = array.array("h")
    a.frombytes(bytes(data))
    return a


def write_wav(path, rate=8000, bits=16, channels=1, frames=800, extra_chunk=False):
    if bits == 16:
        body = b"".join(struct.pack("<h", int(8000 * math.sin(i / 5))) * channels
                        for i in range(frames))
    else:
        body = bytes((128 + int(100 * math.sin(i / 5))) & 255 for i in range(frames * channels))
    fmt = struct.pack("<HHIIHH", 1, channels, rate, rate * channels * bits // 8,
                      channels * bits // 8, bits)
    chunks = b"fmt " + struct.pack("<I", len(fmt)) + fmt
    if extra_chunk:
        chunks += b"LIST" + struct.pack("<I", 5) + b"abcde\x00"     # ungerade Länge + Füllbyte
    chunks += b"data" + struct.pack("<I", len(body)) + body
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 4 + len(chunks)) + b"WAVE" + chunks)
    return body


# ================================================================ Noten
def test_note_frequencies():
    assert round(notes.note_hz("A", 4)) == 440
    assert round(notes.note_hz("C", 4)) == 262
    assert notes.note_hz("H", 4) == notes.note_hz("B", 4)
    assert round(notes.note_hz("Eb", 4)) == round(notes.note_hz("D#", 4)) == 311
    assert round(notes.note_hz("A", 5)) == 880


def test_parse_simple_notation():
    seq = notes.parse("C4 E4 G4 C5:2", tempo=120)
    assert [ms for _, ms in seq] == [500, 500, 500, 1000]
    assert [hz for hz, _ in seq] == [262, 330, 392, 523]
    assert notes.parse("A4:8 P:4 -:16 440:2 G4:4.") == [
        (440, 250), (0, 500), (0, 125), (440, 1000), (392, 750)]
    assert notes.parse("c4, e4") == [(262, 500), (330, 500)]          # Komma, klein
    assert notes.parse("A") == [(440, 500)]                            # Oktave 4
    assert notes.parse([(440, 100), (0, 50)]) == [(440, 100), (0, 50)]


@pytest.mark.parametrize("bad", ["X4", "C4:3", "C4:x", "", "C#x4", "Hb#q"])
def test_parse_errors(bad):
    with pytest.raises((ValueError, IndexError)):
        notes.parse(bad)


def test_rtttl():
    seq = notes.parse("Test:d=4,o=5,b=120:8c,e,p,2g6.,16a#,c.6")
    assert seq == [(523, 250), (659, 500), (0, 500), (1568, 1500),
                   (932, 125), (1047, 750)]
    # Standardwerte d=4, o=6, b=63 und leere Kopfzeile
    assert notes.parse("x::a") == [(1760, 952)]


def test_effects_parse():
    for name in sound.effects():
        seq = notes.effect(name)
        assert seq and all(hz >= 0 and ms > 0 for hz, ms in seq)
    assert notes.effect("gibts nicht") is None


# ================================================================ Start
def test_init_errors(snd):
    assert "Pin fehlt" in raises(sound.init)
    assert "nicht beides" in raises(sound.init, pin=4, bclk=14, lrc=13, din=15)
    assert "alle drei" in raises(sound.init, bclk=14, lrc=13)
    assert "nur einmal" in raises(sound.init, bclk=14, lrc=14, din=4)
    assert "Taste ok" in raises(sound.init, pin=27)          # Taste OK liegt auf 27
    assert "LCD SDA" in raises(sound.init, bclk=21, lrc=13, din=4)
    assert "noch nicht gestartet" in raises(sound.beep)
    assert not sound.is_ready()


def test_deinit_releases_pin(snd):
    sound.init(pin=4)
    assert 4 in PWM.active and sound.kind() == "pwm"
    sound.deinit()
    assert 4 not in PWM.active and not sound.is_ready()


# ================================================================ PWM
def test_pwm_beep_blocking(snd):
    sound.init(pin=4)
    t0 = snd.clock.t
    sound.beep(1000, 100)
    assert snd.clock.t - t0 >= 100                      # hat gewartet
    on = [e for e in PWM.log if e[3] > 0]
    off = [e for e in PWM.log if e[3] == 0 and e[0] > on[0][0]]
    assert on[0][2] == 1000
    assert 100 <= off[0][0] - on[0][0] <= 110           # Länge stimmt
    assert PWM.sounding() == 0 and not sound.is_playing()


def test_pwm_melody_in_background(snd):
    sound.init(pin=4)
    sound.play("A4 C5 E5", tempo=120)                   # je 500 ms (450 Ton + 50 Pause)
    assert PWM.sounding() == 440 and sound.is_playing()
    heard = []
    for _ in range(170):
        lcdlib.update()                                 # eigene Hauptschleife
        snd.clock.t += 10
        heard.append(PWM.sounding())
    assert [440, 523, 659] == [f for i, f in enumerate(heard)
                               if f and (i == 0 or heard[i - 1] != f)]
    assert 0 in heard                                    # kurze Pausen zwischen Noten
    assert not sound.is_playing() and PWM.sounding() == 0


def test_melody_plays_while_menu_runs(snd):
    sound.init(pin=4)
    m = lcdlib.Menu("TEST")
    m.add("A", lambda: lcdlib.EXIT)
    heard = set()
    sound.play("C5:8 E5:8 G5:8", tempo=120)
    snd.keys(("wait", 300), lambda: heard.add(PWM.sounding()), ("wait", 300),
             lambda: heard.add(PWM.sounding()), "ok")
    m.run()
    assert {659, 784} <= heard or {523, 659} <= heard or len(heard - {0}) >= 2
    assert sound.is_playing()                            # Menü zu, Melodie läuft weiter
    lcdlib.sleep_ms(300)
    assert not sound.is_playing()


def test_loop_and_stop(snd):
    sound.init(pin=4)
    sound.play("A4:16", loop=True)
    for _ in range(100):
        lcdlib.sleep_ms(20)
    assert sound.is_playing()
    sound.stop()
    assert not sound.is_playing() and PWM.sounding() == 0


def test_continuous_tone(snd):
    sound.init(pin=4)
    sound.tone(523)
    lcdlib.sleep_ms(2000)
    assert PWM.sounding() == 523
    sound.no_tone()
    assert PWM.sounding() == 0


def test_volume_and_mute(snd):
    sound.init(pin=4, volume=10)
    sound.tone(440)
    loud = PWM.active[4].duty_u16()
    sound.volume(3)
    sound.tone(440)
    quiet = PWM.active[4].duty_u16()
    assert loud == 32768 and 0 < quiet < loud
    assert sound.volume() == 3
    sound.volume(99)
    assert sound.volume() == 10
    sound.mute()
    assert PWM.sounding() == 0 and sound.is_muted()
    sound.beep()
    assert all(e[3] == 0 for e in PWM.log[-3:])
    sound.mute(False)
    sound.tone(440)
    assert PWM.sounding() == 440


def test_tone_and_melody_errors(snd):
    sound.init(pin=4)
    assert "Melodie fehlerhaft" in raises(sound.play, "C4 Q9")
    assert "Unbekannter Ton" in raises(sound.effect, "blub")
    assert "Zahlen" in raises(sound.tone, "laut")
    assert "I2S-Verstärker" in raises(sound.play_wav, "x.wav")


# ================================================================ Rückmeldung
def test_feedback_key_clicks(snd):
    sound.init(pin=4)
    sound.feedback()
    lcdlib.press("down")
    assert PWM.sounding() == 2400                        # Klick
    lcdlib.sleep_ms(50)
    assert PWM.sounding() == 0
    lcdlib.press("ok")
    assert PWM.sounding() == 1600                        # etwas anderer Ton für OK
    lcdlib.sleep_ms(50)
    # Melodie wird von Klicks nicht unterbrochen
    sound.play("A4:2")
    lcdlib.press("down")
    assert PWM.sounding() == 440
    sound.stop()
    sound.feedback(False)
    lcdlib.press("down")
    assert PWM.sounding() == 0


def test_feedback_errors_and_warnings(snd):
    sound.init(pin=4)
    sound.feedback(keys=False)
    heard = []
    snd.keys(lambda: heard.append(PWM.sounding()), "ok")
    lcdlib.error("KAPUTT")
    assert heard and heard[0] == 196                     # tiefer Fehlerton
    lcdlib.sleep_ms(600)
    lcdlib.press("down")
    assert PWM.sounding() == 0                           # keys=False: kein Klick
    lcdlib.print_at(99, 0, "x")                          # report() -> Fehlerton
    assert PWM.sounding() == 196
    lcdlib.sleep_ms(600)
    snd.keys("ok")
    lcdlib.alert("ACHTUNG")
    assert any(e[2] == 880 and e[3] > 0 for e in PWM.log)


def test_feedback_survives_rig_reset_hooks(snd):
    # Hintergrund-Wiedergabe meldet sich bei jedem play() neu an
    sound.init(pin=4)
    state.buttons.hooks.clear()
    sound.play("A4:8 C5:8")
    for _ in range(60):
        lcdlib.sleep_ms(10)
    assert not sound.is_playing()


# ================================================================ I2S
def test_i2s_tone_length_and_pitch(snd):
    sound.init(bclk=14, lrc=13, din=15, volume=10)
    dev = i2s()
    assert dev.pins == (14, 13, 15) and dev.rate == 16000 and dev.bits == 16
    sound.tone(1000, 200, wait=True)
    s = samples(dev.data)
    tone_part = s[:3200]                                  # 200 ms bei 16 kHz
    assert len(s) >= 3200 and max(tone_part) > 25000      # laut
    crossings = sum(1 for i in range(1, len(tone_part))
                    if tone_part[i - 1] < 0 <= tone_part[i])
    assert 195 <= crossings <= 205                        # ~1000 Hz
    assert all(v == 0 for v in s[3200:])                  # danach Stille
    assert not sound.is_playing()


def test_i2s_volume_scales_amplitude(snd):
    sound.init(bclk=14, lrc=13, din=15, volume=4)
    sound.tone(440, 100, wait=True)
    assert 3000 < max(samples(i2s().data)) < 8000


def test_i2s_background_writes_ahead_only(snd):
    sound.init(bclk=14, lrc=13, din=15)
    sound.play("A4:1", tempo=60)                          # 4 Sekunden
    dev = i2s()
    lcdlib.update()
    first = len(dev.data)
    assert first <= 120 * 32                              # ~100 ms Vorlauf (32 Bytes/ms)
    for _ in range(50):
        lcdlib.sleep_ms(20)
    assert len(dev.data) > first + 900 * 32 - 2000        # läuft mit der Zeit weiter
    sound.stop()
    assert i2s() is not dev                               # sofort still: neu gestartet


def test_i2s_melody_blocking(snd):
    sound.init(bclk=14, lrc=13, din=15)
    t0 = snd.clock.t
    sound.play("C5:8 E5:8", wait=True)
    assert snd.clock.t - t0 >= 500
    assert not sound.is_playing()


# ================================================================ WAV
def test_wav_16bit_mono(snd, tmp_path):
    p = str(tmp_path / "ding.wav")
    body = write_wav(p, rate=8000, extra_chunk=True)
    sound.init(bclk=14, lrc=13, din=15, volume=10)
    assert sound.wav_info(p) == (8000, 16, 1, 0.1)
    sound.play_wav(p)
    dev = i2s()
    assert dev.rate == 8000 and dev.format == fake_machine.I2S.MONO
    assert bytes(dev.data[:len(body)]) == body            # unverändert bei Lautstärke 10
    assert not sound.is_playing()
    sound.beep()                                          # danach wieder Tonformat
    assert i2s().rate == 16000


def test_wav_quieter_and_8bit_and_stereo(snd, tmp_path):
    p16 = str(tmp_path / "a.wav")
    body = write_wav(p16)
    sound.init(bclk=14, lrc=13, din=15, volume=5)
    sound.play_wav(p16)
    got = samples(i2s().data[:len(body)])
    orig = samples(body)
    assert max(got) == max(orig) >> 3                     # Lautstärke 5 -> 1/8

    p8 = str(tmp_path / "b.wav")
    write_wav(p8, bits=8, frames=400)
    sound.volume(10)
    before = len(i2s().data)
    sound.play_wav(p8)
    dev = i2s()
    assert dev.bits == 16                                 # 8 Bit wird umgerechnet
    s = samples(dev.data[before:])
    assert 20000 < max(s[:400]) <= 25600

    ps = str(tmp_path / "c.wav")
    write_wav(ps, channels=2, rate=22050)
    sound.play_wav(ps)
    assert i2s().format == fake_machine.I2S.STEREO and i2s().rate == 22050


def test_wav_background_and_stop_closes_file(snd, tmp_path):
    p = str(tmp_path / "lang.wav")
    write_wav(p, rate=16000, frames=32000)               # 2 Sekunden
    sound.init(bclk=14, lrc=13, din=15)
    sound.play_wav(p, wait=False)
    assert sound.is_playing()
    f = sound._s["player"].wav_file
    lcdlib.sleep_ms(500)
    sound.stop()
    assert f.closed and not sound.is_playing()


@pytest.mark.parametrize("content,msg", [
    (b"hallo welt", "keine WAV-Datei"),
    (b"RIFF\x00\x00\x00\x00WAVEfmt \x10\x00\x00\x00" + struct.pack("<HHIIHH", 1, 1, 8000, 24000, 3, 24),
     "24 Bit"),
    (b"RIFF\x00\x00\x00\x00WAVEfmt \x10\x00\x00\x00" + struct.pack("<HHIIHH", 2, 1, 8000, 4000, 1, 16),
     "komprimiert"),
    (b"RIFF\x00\x00\x00\x00WAVE", "kein Tonteil"),
])
def test_wav_errors(snd, tmp_path, content, msg):
    p = str(tmp_path / "x.wav")
    with open(p, "wb") as f:
        f.write(content)
    sound.init(bclk=14, lrc=13, din=15)
    assert msg in raises(sound.play_wav, p)
    assert sound.wav_info(p) is None


def test_wav_missing_file(snd):
    sound.init(bclk=14, lrc=13, din=15)
    assert "/sd/fehlt.wav" in raises(sound.play_wav, "fehlt.wav")


def test_sound_files_compile_for_micropython():
    """Keine verschachtelten Formatangaben u. Ä. (mpy-cross prüft build_mpy)."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name in ("__init__.py", "notes.py", "player.py", "wav.py"):
        src = open(os.path.join(here, "lcdlib", "sound", name), encoding="utf-8").read()
        assert "{:.{" not in src and "os.path" not in src


def test_i2s_never_writes_more_than_buffer(snd, tmp_path):
    """44,1 kHz stereo: 100 ms wären mehr als der I2S-Puffer -> begrenzen,
    damit write() nie wartet und das Menü flüssig bleibt."""
    p = str(tmp_path / "cd.wav")
    write_wav(p, rate=44100, channels=2, frames=44100)
    sound.init(bclk=14, lrc=13, din=15)
    sound.play_wav(p, wait=False)
    dev = i2s()
    bpms = 44100 * 4 / 1000
    for _ in range(40):
        lcdlib.update()
        played = (snd.clock.t - sound._s["player"].start_t) * bpms
        assert len(dev.data) - played <= dev.ibuf * 3 // 4 + 2048
        snd.clock.t += 10
    sound.stop()


def test_arduino_tone_notone(snd):
    from lcdlib import tone, noTone
    LAUTSPRECHER = 4
    tone(LAUTSPRECHER, 440)                      # startet Ton am Pin selbst
    assert sound.kind() == "pwm" and PWM.sounding() == 440
    noTone(LAUTSPRECHER)
    assert PWM.sounding() == 0
    t0 = snd.clock.t
    tone(LAUTSPRECHER, 880, 300)                 # mit Dauer: wartet
    assert snd.clock.t - t0 >= 300
    assert PWM.sounding() == 0
    tone(5, 660)                                 # anderer Pin: wechselt
    assert sound._s["pins"] == (5,) and PWM.sounding() == 660
    noTone(4)                                    # fremder Pin: bleibt an
    assert PWM.sounding() == 660
    lcdlib.no_tone()
    assert PWM.sounding() == 0
    sound.tone(440)
    sound.noTone(5)
    assert PWM.sounding() == 0


def test_i2s_ton_startet_sofort(snd):
    """Der Ton muss gleich beim Befehl in den Verstärker – nicht erst beim
    nächsten Tasten-Einlesen (sonst hörbare Verzögerung)."""
    sound.init(bclk=14, lrc=13, din=15)
    dev = i2s()
    n = len(dev.data)
    sound.tone(1000)
    assert len(dev.data) > n
    sound.stop()
    dev = i2s()                     # stop() startet I2S neu
    n = len(dev.data)
    sound.play("C4 E4")
    assert len(i2s().data) > n
    sound.stop()
