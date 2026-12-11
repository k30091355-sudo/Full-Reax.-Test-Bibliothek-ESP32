# lcdlib.sound – Töne, Melodien und WAV-Dateien am ESP32.
#
#   from lcdlib import sound
#
#   # A) einfacher Lautsprecher (über Transistor/Verstärker) oder Piezo:
#   sound.init(pin=4)
#   # B) I2S-Verstärker MAX98357A + normaler Lautsprecher (besserer Klang, WAV):
#   sound.init(bclk=14, lrc=13, din=4)
#
#   sound.beep()                         # kurzer Piep
#   sound.tone(440, 500)                 # 440 Hz, 0,5 Sekunden
#   sound.effect("ok")                   # eingebaute Töne: sound.effects()
#   sound.play("C4 E4 G4 C5:2")          # Melodie im Hintergrund
#   sound.play_wav("/sd/ding.wav")       # nur mit I2S-Verstärker
#   sound.volume(5)                      # 0 (still) bis 10 (laut)
#   sound.feedback()                     # Klick bei Tastendruck, Ton bei Fehlern
#
# Ein Lautsprecher darf NIE direkt an einen GPIO: siehe docs/HARDWARE.md.
# Ein LCD ist für den Ton NICHT nötig – lcdlib.init(...) darf fehlen.

from .. import state
from ..core import errors as _errors
from ..core.errors import report as _report
from . import notes as _notes



def report(message):
    """Ton-Fehler melden (Überschrift TON-FEHLER statt LCD ERROR)."""
    return _report(message, "TON-FEHLER")


_s = {"player": None, "feedback": False, "keys": True, "errors": True, "pins": ()}


# ================================================================ Start
def init(pin=None, bclk=None, lrc=None, din=None, volume=7, i2s_id=0):
    """Tonausgabe starten.

    pin=4                      PWM: Piezo oder Lautsprecher über Transistor/Verstärker
    bclk=14, lrc=13, din=4     I2S-Verstärker (z. B. MAX98357A), Beschriftung wie auf dem Modul
    volume                     0 (still) bis 10 (laut)"""
    from .player import Player, PWMOut, I2SOut
    deinit()
    i2s = bclk is not None or lrc is not None or din is not None
    if i2s and pin is not None:
        return report("Ton: entweder pin=... (einfacher Lautsprecher) ODER\n"
                      "bclk=..., lrc=..., din=... (I2S-Verstärker) angeben, nicht beides.")
    if i2s and None in (bclk, lrc, din):
        return report("Ton: Für den I2S-Verstärker alle drei Pins angeben:\n"
                      "sound.init(bclk=14, lrc=13, din=4)")
    if not i2s and pin is None:
        return report("Ton: Pin fehlt. Beispiele:\n"
                      "sound.init(pin=4)                    einfacher Lautsprecher/Piezo\n"
                      "sound.init(bclk=14, lrc=13, din=4)   I2S-Verstärker MAX98357A")
    pins = (bclk, lrc, din) if i2s else (pin,)
    if len(set(pins)) != len(pins):
        return report("Ton: Jeder Pin darf nur einmal vorkommen: {}".format(pins))
    clash = _conflict(pins)
    if clash:
        return report(clash)
    _piezo_freigeben(pins)
    try:
        out = I2SOut(bclk, lrc, din, i2s_id) if i2s else PWMOut(pin)
    except Exception as e:
        return report("Ton konnte nicht gestartet werden ({}).\nPins {} prüfen.".format(e, pins))
    _s["player"] = Player(out, _clamp_volume(volume))
    _s["pins"] = pins
    return True


def deinit():
    """Tonausgabe beenden und Pins freigeben."""
    p = _s["player"]
    if p is not None:
        p.stop()
        p.out.deinit()
    _s["player"] = None
    _s["pins"] = ()
    feedback(False)


def is_ready():
    return _s["player"] is not None


def kind():
    """"pwm", "i2s" oder None."""
    p = _s["player"]
    return p.out.kind if p else None


def _piezo_freigeben(pins):
    """Benutzt lcdlib.piezo einen dieser Pins, wird er dort freigegeben."""
    import sys
    pz = sys.modules.get("lcdlib.piezo")
    if pz is None:
        return
    for p in pins:
        obj = pz._pwm.pop(p, None)
        pz._hz.pop(p, None)
        pz._aktiv.pop(p, None)
        if obj is not None:
            try:
                obj.duty_u16(0)
                obj.deinit()
            except Exception:
                pass


def _conflict(pins):
    """Belegt der Ton einen Pin, den schon Tasten oder das LCD benutzen?"""
    used = {}
    for name, b in state.buttons.buttons.items():
        if getattr(b, "pin_number", None) is not None:
            used[b.pin_number] = "Taste " + name
    lcd = state.lcd
    if lcd is not None:
        used[lcd.config.sda] = "LCD SDA"
        used[lcd.config.scl] = "LCD SCL"
    for p in pins:
        if p in used:
            return "Ton: GPIO {} ist schon belegt ({}).\nAnderen Pin wählen.".format(p, used[p])
    return None


def _player():
    p = _s["player"]
    if p is None:
        report("Ton ist noch nicht gestartet.\nZuerst sound.init(pin=...) aufrufen.")
    return p


def _hook():
    """Hintergrund-Wiedergabe an die Tastenabfrage hängen."""
    hooks = state.buttons.hooks
    if update not in hooks:
        hooks.append(update)


def _clamp_volume(v):
    try:
        v = int(v)
    except (TypeError, ValueError):
        report("Lautstärke muss eine Zahl von 0 bis 10 sein, nicht {!r}.".format(v))
        return 7
    return max(0, min(10, v))


# ================================================================ Töne
def beep(hz=1000, ms=100):
    """Kurzer Piep (wartet, bis er fertig ist)."""
    return tone(hz, ms, wait=True)


def tone(hz, ms=None, wait=False):
    """Ton mit Frequenz hz. ms=None: Dauerton bis stop()."""
    p = _player()
    if p is None:
        return False
    try:
        hz = int(hz)
        if ms is not None:
            ms = int(ms)
    except (TypeError, ValueError):
        return report("tone(): hz und ms müssen Zahlen sein, z. B. tone(440, 500).")
    if hz < 0 or (ms is not None and ms < 0):
        return report("tone(): hz und ms dürfen nicht negativ sein.")
    if ms is None:
        p.tone(hz)
        _hook()
        return True
    p.play([(hz, ms)], kind="tone", wait=wait)
    _hook()
    return True


def no_tone(pin=None):
    """Ton aus (wie noTone() bei Arduino). pin wird nur der Ähnlichkeit
    wegen angenommen."""
    stop()


noTone = no_tone


def play(melody, tempo=120, wait=False, loop=False):
    """Melodie spielen.

    melody   Notenschrift "C4 E4 G4 C5:2", RTTTL-Klingelton oder
             Liste [(Hz, ms), ...]
    tempo    Schläge (Viertel) pro Minute
    wait     True: warten bis fertig; False: läuft im Hintergrund weiter
    loop     True: immer wiederholen (bis stop())"""
    p = _player()
    if p is None:
        return False
    try:
        seq = _notes.parse(melody, tempo)
    except (ValueError, TypeError, IndexError) as e:
        return report("Melodie fehlerhaft bei '{}'.\nBeispiel: sound.play(\"C4 E4 G4 C5:2\")"
                      .format(e))
    p.play(seq, kind="melody", wait=wait, loop=loop)
    _hook()
    return True


def effect(name, wait=False):
    """Eingebauten Ton spielen: sound.effects() zeigt alle Namen."""
    p = _player()
    if p is None:
        return False
    seq = _notes.effect(name)
    if seq is None:
        return report("Unbekannter Ton '{}'. Vorhanden: {}".format(name, ", ".join(effects())))
    p.play(seq, kind="effect", wait=wait)
    _hook()
    return True


def effects():
    """Namen der eingebauten Töne."""
    return sorted(_notes.EFFECTS.keys())


def play_wav(path, wait=True):
    """WAV-Datei abspielen (nur mit I2S-Verstärker).
    Unkomprimiert, 8 oder 16 Bit, mono oder stereo. Gut: 16 Bit, 16000 Hz, mono.
    Dateien auf der SD-Karte: "/sd/name.wav"."""
    from . import wav as _wav
    p = _player()
    if p is None:
        return False
    if p.out.kind != "i2s":
        return report("WAV-Dateien brauchen einen I2S-Verstärker (z. B. MAX98357A):\n"
                      "sound.init(bclk=14, lrc=13, din=4)")
    try:
        f = open(path, "rb")
    except OSError:
        return report("WAV-Datei '{}' nicht gefunden.\nAuf der SD-Karte: \"/sd/{}\""
                      .format(path, str(path).lstrip("/")))
    try:
        info = _wav.read_header(f)
    except (ValueError, OSError) as e:
        f.close()
        return report("WAV-Datei '{}' geht nicht: {}.\nTipp: als WAV, 16 Bit, mono speichern."
                      .format(path, e))
    p.stop()
    out = p.out
    v = p.volume()
    shift = 0 if v >= 10 else -(1 + (9 - v) // 2) if v > 0 else -16
    gain8 = int(256 * (v / 10) ** 2)
    try:
        out.open(info.rate, 16, info.channels)
    except Exception as e:
        f.close()
        return report("WAV-Format wird nicht unterstützt ({} Hz): {}\nTipp: als WAV, 16 Bit, mono, 8000–44100 Hz speichern.".format(info.rate, e))
    f.seek(info.data_start)
    p.play_stream(_wav.chunks(f, info, out.shift, shift, gain8), kind="wav", wait=False)
    p.wav_file = f
    _hook()
    if wait:
        p.wait()
    return True


def wav_info(path):
    """(Abtastrate, Bit, Kanäle, Sekunden) einer WAV-Datei oder None."""
    from . import wav as _wav
    try:
        with open(path, "rb") as f:
            i = _wav.read_header(f)
    except (OSError, ValueError) as e:
        report("WAV-Datei '{}': {}".format(path, e))
        return None
    return (i.rate, i.bits, i.channels, round(i.seconds(), 2))


# ================================================================ Steuerung
def stop():
    """Ton/Melodie/WAV sofort beenden."""
    p = _s["player"]
    if p is not None:
        p.stop()


def is_playing():
    p = _s["player"]
    return bool(p and p.is_playing())


def wait():
    """Warten, bis die laufende Melodie fertig ist."""
    p = _s["player"]
    if p is not None:
        p.wait()


def update(now=None):
    """Hintergrund-Wiedergabe weiterführen. Läuft automatisch in Menüs,
    lcdlib.update() und lcdlib.sleep_ms(); nur in Schleifen mit time.sleep()
    selbst aufrufen."""
    p = _s["player"]
    if p is not None:
        p.update(now)


def volume(level=None):
    """Lautstärke 0..10 setzen oder (ohne Angabe) abfragen."""
    p = _s["player"]
    if level is None:
        return p.vol if p else None
    if p is None:
        return _player()
    p.vol = _clamp_volume(level)
    return p.vol


def mute(on=True):
    """Stumm schalten (on=False: wieder an)."""
    p = _s["player"]
    if p is None:
        return _player()
    p.muted = bool(on)
    if on:
        p.stop()


def is_muted():
    p = _s["player"]
    return bool(p and p.muted)


# ================================================================ Rückmeldung
def feedback(on=True, keys=True, errors=True):
    """Töne bei Bedienung: Klick bei Tastendruck, Ton bei Fehlern/Warnungen.
    Spielt gerade eine Melodie, wird sie für Klicks nicht unterbrochen."""
    _s["feedback"] = bool(on)
    _s["keys"] = bool(keys)
    _s["errors"] = bool(errors)
    if on:
        state.buttons.on_event = _on_key
        state.sound_event = _on_event
        _errors._state["hook"] = _on_report
    else:
        if state.buttons.on_event is _on_key:
            state.buttons.on_event = None
        if state.sound_event is _on_event:
            state.sound_event = None
        if _errors._state["hook"] is _on_report:
            _errors._state["hook"] = None


def _busy(p):
    """Läuft etwas, das ein Klick nicht unterbrechen soll?"""
    return p.kind in ("melody", "wav") or (p.kind == "tone" and not p.seq)


def _on_key(name, kind):
    p = _s["player"]
    if p is None or not _s["keys"] or kind not in ("press", "repeat") or _busy(p):
        return
    seq = _notes.effect("taste" if name == "ok" else "klick")
    p.play(seq, kind="effect")
    _hook()


def _on_event(name):
    p = _s["player"]
    if p is None or not _s["errors"] or p.kind in ("melody", "wav"):
        return
    seq = _notes.effect(name)
    if seq:
        p.play(seq, kind="effect")
        _hook()


def _on_report():
    _on_event("fehler")
