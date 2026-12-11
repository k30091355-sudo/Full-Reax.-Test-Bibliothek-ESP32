# 62 – Datenlogger: Messwerte mit Datum und Uhrzeit als CSV-Datei (für Excel)
#
# Sensor/Poti an GPIO 34, SD-Karte (SCK 18, MISO 19, MOSI 23, CS 5),
# Uhrzeitmodul + LCD an SDA 21 / SCL 22.
# Ohne SD-Karte zum Ausprobieren: sd.init(folder="/daten") (speichert im ESP32).
from machine import ADC, Pin
import lcdlib
from lcdlib import sd, rtc

DATEI = "messwerte.csv"
sensor = ADC(Pin(34))
sensor.atten(ADC.ATTN_11DB)

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)
rtc.init()                  # Systemuhr stellen -> Datum/Uhrzeit in der CSV-Datei
sd.init(sck=18, miso=19, mosi=23, cs=5)


def messen():
    return sensor.read_u16() * 100 // 65535        # 0 ... 100 %


def aufnehmen():
    abstand = menu.get_value("Abstand s")
    anzahl = menu.get_value("Anzahl")
    balken = lcdlib.Progress("MESSE", anzahl)
    for nr in range(anzahl):
        wert = messen()
        sd.log(DATEI, {"Wert": wert})
        balken.update(nr + 1)
        lcdlib.print_line(3, "Wert {} %  ←=Stopp".format(wert))
        for _ in range(abstand * 10):              # warten, dabei auf ← achten
            if lcdlib.button_pressed("left"):
                lcdlib.message("Abgebrochen nach\n{} Werten".format(nr + 1), seconds=2)
                return
            lcdlib.sleep_ms(100)
    lcdlib.message("{} Werte\ngespeichert".format(anzahl), seconds=2)


def live():
    seite = lcdlib.Page("LIVE-WERT", refresh_ms=500)
    seite.add_text(0, 1, lambda: "Wert: {:3d} %".format(messen()))
    seite.add_text(0, 2, lambda: rtc.time_str())
    seite.add_text(0, 3, "← = zurück")
    seite.run()


def ansehen():
    if sd.exists(DATEI):
        sd.show_file(DATEI)
    else:
        lcdlib.message("Noch keine Daten")


def loeschen():
    if not sd.exists(DATEI):
        lcdlib.message("Noch keine Daten")
    elif lcdlib.confirm("Alle Daten löschen?", default=False):
        sd.delete(DATEI)
        lcdlib.message("Gelöscht")


menu = lcdlib.Menu("DATENLOGGER")
menu.add("Messung starten", aufnehmen)
menu.add_list("Abstand s", [1, 5, 10, 60])
menu.add_range("Anzahl", 10, 1, 500)
menu.add("Live-Wert", live)
menu.add("Daten ansehen", ansehen)
menu.add("Daten löschen", loeschen)
menu.add("Speicherplatz", sd.show_info)
menu.run()
