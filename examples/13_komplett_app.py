# 13 – Komplette Anwendung: Messstation mit Menü, Live-Seite, Formular,
#      SD-Protokoll und WLAN-Übertragung
import lcdlib
from lcdlib import sd

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

try:
    sd.init()
    SD_OK = True
except lcdlib.LCDError:
    sd.init(folder="/daten")          # Ersatz: interner Flash
    SD_OK = False

einst = {"NAME": "STATION 1", "INTERVALL": 10, "WLAN": False}
zaehler = [0]


def messen():
    zaehler[0] += 1
    return {"Temperatur": 20 + (zaehler[0] % 10) / 2, "Feuchte": 40 + zaehler[0] % 7}


def live_zeichnen(lcd):
    w = messen()
    lcdlib.print_at(0, 1, "TEMP:   {:.1f}°C".format(w["Temperatur"]))
    lcdlib.print_at(0, 2, "FEUCHTE: {} %".format(w["Feuchte"]))
    lcdlib.print_at(0, 3, "OK=SPEICHERN ←Zurück")


def speichern():
    sd.log("messung.csv", messen())
    lcdlib.message("GESPEICHERT", 1)


live = lcdlib.Page("LIVE", draw=live_zeichnen, refresh_ms=1000)
live.on("ok", speichern)


def einstellungen():
    f = lcdlib.Form("SETUP", confirm=True)
    f.add_text("NAME", max_length=12, default=einst["NAME"])
    f.add_number("INTERVALL", min_value=1, max_value=3600, default=einst["INTERVALL"])
    f.add_yes_no("WLAN", default=einst["WLAN"])
    werte = f.run()
    if werte:
        einst.update(werte)
        lcdlib.message("ÜBERNOMMEN", 1)


def protokoll():
    if sd.exists("messung.csv"):
        sd.show_file("messung.csv")
    else:
        lcdlib.alert("NOCH KEINE DATEN")


def senden():
    import lcdlib.transfer as transfer
    if not einst["WLAN"]:
        lcdlib.alert("WLAN IST AUS")
        return
    ok = transfer.send(ip="192.168.178.50", port=5000, data=messen())
    lcdlib.message("GESENDET" if ok else "SENDEFEHLER", 1.5)


menu = lcdlib.Menu(einst["NAME"])
menu.add("LIVE-WERTE", live)
menu.add("EINSTELLUNGEN", einstellungen)
menu.add("PROTOKOLL", protokoll)
menu.add("SENDEN", senden, status=lambda: "AN" if einst["WLAN"] else "AUS")
menu.add("SD-KARTE", sd.show_info if SD_OK else lambda: lcdlib.alert("KEINE SD-KARTE"))
lcdlib.start(menu)
