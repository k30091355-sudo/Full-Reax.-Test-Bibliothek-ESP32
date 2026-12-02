# lcdlib/transfer/wifi.py
# WLAN-Verbindung des ESP32 (Station-Modus).

from ..utils import timing

_wlan = [None]


def _get():
    if _wlan[0] is None:
        import network
        _wlan[0] = network.WLAN(network.STA_IF)
    return _wlan[0]


def connect(ssid, password, timeout_s=15, show=True):
    """Mit einem WLAN verbinden. Gibt die IP-Adresse zurück oder None.
    show=True: Fortschritt auf dem LCD anzeigen (falls gestartet)."""
    from .. import state
    w = _get()
    w.active(True)
    if w.isconnected():
        return w.ifconfig()[0]
    lcd = state.lcd if show else None
    if lcd:
        lcd.clear()
        lcd.print_at(0, 0, "WLAN...")
        lcd.print_at(0, 1, ssid[: lcd.cols])
    try:
        w.connect(ssid, password)
    except OSError:
        # ESP32: "Wifi Internal Error", wenn noch ein alter Versuch läuft
        try:
            w.disconnect()
        except Exception:
            pass
        timing.sleep_ms(200)
        w.connect(ssid, password)
    start = timing.ticks_ms()
    dots = 0
    while not w.isconnected():
        why = _failed(w)
        if why or timing.ticks_diff(timing.ticks_ms(), start) > timeout_s * 1000:
            if lcd:
                lcd.print_line(0, "WLAN FEHLER")
                if why and lcd.rows > 2:
                    lcd.print_line(2, why)
            print("WLAN: Verbindung zu '{}' fehlgeschlagen{}.".format(
                ssid, (": " + why) if why else " (Zeitüberschreitung)"))
            try:
                w.disconnect()
            except Exception:
                pass
            return None
        timing.sleep_ms(250)
        dots = (dots + 1) % 4
        if lcd:
            lcd.print_line(0, "WLAN" + "." * (dots + 1))
    ip = w.ifconfig()[0]
    if lcd:
        lcd.print_line(0, "WLAN OK")
        lcd.print_line(1, ip)
    print("WLAN verbunden, IP:", ip)
    return ip


def _failed(w):
    """Endgültigen Fehler erkennen (falsches Passwort, Netz nicht gefunden),
    statt bis zum Timeout zu warten. None = noch kein endgültiger Fehler."""
    if not hasattr(w, "status"):
        return None
    try:
        import network
        st = w.status()
    except Exception:
        return None
    for name, text in (("STAT_WRONG_PASSWORD", "FALSCHES PASSWORT"),
                       ("STAT_NO_AP_FOUND", "WLAN NICHT GEFUNDEN"),
                       ("STAT_CONNECT_FAIL", "VERBINDUNG ABGELEHNT")):
        code = getattr(network, name, None)
        if code is not None and st == code:
            return text
    return None


def is_connected():
    try:
        return _get().isconnected()
    except Exception:
        return False


def ip():
    try:
        w = _get()
        return w.ifconfig()[0] if w.isconnected() else None
    except Exception:
        return None


def disconnect():
    try:
        w = _get()
        w.disconnect()
        w.active(False)
    except Exception:
        pass


def sync_time(utc_offset_h=1):
    """Uhrzeit per NTP aus dem Internet holen (für Datum/Uhrzeit in CSV).
    utc_offset_h: 1 = Winterzeit Deutschland, 2 = Sommerzeit."""
    try:
        import ntptime
        import machine
        ntptime.settime()
        import time
        t = time.localtime(time.time() + int(utc_offset_h * 3600))
        machine.RTC().datetime((t[0], t[1], t[2], t[6] + 1, t[3], t[4], t[5], 0))
        return True
    except Exception as e:
        print("Zeit-Sync fehlgeschlagen:", e)
        return False
