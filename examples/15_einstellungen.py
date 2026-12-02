# 15 – Einstellungsmenü mit Werten direkt im Menü + Energiesparmodus
#
#   ┌────────────────────┐
#   │   EINSTELLUNGEN    │
#   │→WLAN            AN │   OK, ← oder → schaltet um
#   │ MODUS       AUTO  │   ← / → blättert durch die Liste
#   │ HELLIGKEIT   50%  ↓│   ← / → ändert, OK = großer Zähler
#   └────────────────────┘
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

# Nach 30 Sekunden ohne Taste: Licht aus. Erster Tastendruck weckt nur auf.
lcdlib.set_idle(30)


def helligkeit_geaendert(wert):
    print("Helligkeit jetzt", wert)     # z. B. PWM einer LED setzen


menu = lcdlib.Menu("EINSTELLUNGEN")
menu.add_toggle("WLAN", True)
menu.add_list("MODUS", ["AUTO", "MANUELL", "AUS"])
menu.add_range("HELLIGKEIT", 50, 0, 100, step=10, unit="%", on_change=helligkeit_geaendert)
menu.add_range("SPANNUNG", 3.3, 0, 5, step=0.1, unit="V", decimals=1)
menu.add("SPEICHERN", lambda: lcdlib.EXIT)
menu.run()

# Werte auslesen
print(menu.values())            # [("WLAN", True), ("MODUS", "AUTO"), ...]
if menu.get_value("WLAN"):
    print("WLAN wird eingeschaltet, Modus:", menu.get_value("MODUS"))
lcdlib.message("GESPEICHERT")
