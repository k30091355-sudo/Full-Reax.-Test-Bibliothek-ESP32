# 11 – Messwerte per WLAN an den Computer senden (CSV/Excel)
#
# Am Computer zuerst starten (Ordner pc):   python receiver.py
# Der Empfänger zeigt die IP an, die hier eingetragen wird.
import lcdlib
import lcdlib.transfer as transfer

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

transfer.connect("MeinWLAN", "MeinPasswort")     # zeigt den Fortschritt am LCD
transfer.sync_time(utc_offset_h=1)               # optional: richtige Uhrzeit
transfer.configure(ip="192.168.178.50", port=5000)


def messen():
    # hier echte Sensoren auslesen; Liste von Paaren = feste Reihenfolge
    return [("Temperatur", 22.5), ("Luftfeuchtigkeit", 48), ("Spannung", 3.71)]


# 1) einmalig senden
transfer.send(data={"Temperatur": 22.5, "Luftfeuchtigkeit": 48})

# 2) per Knopfdruck (OK) senden
transfer.send_on_button("ok", messen)

# 3) automatisch alle 10 Sekunden
auto = transfer.auto(10, messen, on_result=lambda ok: lcdlib.print_at(0, 3, "LETZTES: " + ("OK " if ok else "FEHLER")))

lcdlib.clear()
lcdlib.print_at(0, 0, "SENDE ALLE 10 S")
lcdlib.print_at(0, 1, "OK = JETZT SENDEN")
while True:
    auto.update()       # automatisch senden (nicht blockierend)
    lcdlib.update()     # Tasten (OK = senden)
    lcdlib.sleep_ms(20)
