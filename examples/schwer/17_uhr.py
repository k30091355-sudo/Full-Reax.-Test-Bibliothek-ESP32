# 17 – Uhrzeitmodul (RTC): Uhrzeit anzeigen, mit den Tasten stellen, Temperatur
#
# Verkabelung (docs/HARDWARE.md, Abschnitt „Uhrzeitmodul“):
#   DS3231 / DS1307 / PCF8563 an dieselben Leitungen wie das LCD:
#   VCC -> 3V3, GND -> GND, SDA -> GPIO 21, SCL -> GPIO 22
#
#   ┌────────────────────┐
#   │DONNERSTAG          │
#   │     03.12.2026     │
#   │      14:30:05      │
#   │ 21.5°C     OK=MENÜ │
#   └────────────────────┘
import lcdlib
from lcdlib import rtc

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

rtc.init()                                  # Modul suchen, Systemuhr stellen

if rtc.lost_power():                        # neues Modul oder Knopfzelle leer
    lcdlib.message("UHR STELLEN!", seconds=1)
    rtc.set_with_buttons()


def internet():
    # Uhr aus dem Internet stellen (WLAN nötig):
    #   import lcdlib.transfer as transfer
    #   transfer.connect("MeinWLAN", "MeinPasswort")
    #   rtc.sync_ntp()
    lcdlib.message("SIEHE 17_uhr.py")


def menu():
    m = lcdlib.Menu("UHR")
    m.add("STELLEN", rtc.set_with_buttons)
    m.add("AUS DEM INTERNET", internet)
    m.add("Zurück", lambda: lcdlib.EXIT)
    m.run()


while True:
    lcdlib.print_line(0, rtc.weekday_name().upper())
    lcdlib.print_center(1, rtc.date_str())
    lcdlib.print_center(2, rtc.time_str())
    t = rtc.temperature() if rtc.chip() == "DS3231" else None
    lcdlib.print_line(3, (" {}°C".format(t) if t is not None else "") + "     OK=MENÜ", align="right")
    if lcdlib.button_pressed("ok"):
        menu()
        lcdlib.clear()
    if lcdlib.button_pressed("left"):       # links = Beispiel beenden
        break
    lcdlib.sleep_ms(200)                    # sleep_ms: Tasten bleiben bedienbar

lcdlib.clear()
