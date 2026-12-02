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
    w.connect(ssid, password)
    start = timing.ticks_ms()
    dots = 0
    while not w.isconnected():
        if timing.ticks_diff(timing.ticks_ms(), start) > timeout_s * 1000:
            if lcd:
                lcd.print_line(0, "WLAN FEHLER")
            print("WLAN: Verbindung zu '{}' fehlgeschlagen.".format(ssid))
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
