# 09 – Dialoge, Fortschritt, Statusanzeigen
import time
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

lcdlib.message("WILLKOMMEN", 1.5)

if lcdlib.confirm("DEMO STARTEN?"):
    p = lcdlib.Progress("LADEN...", 40)
    for i in range(40):
        p.step()
        time.sleep(0.05)

    lcdlib.loading("VERBINDE", 1.5)

    licht = lcdlib.toggle("LICHT", True)
    modus = lcdlib.selector("MODUS", ["AUTO", "MANUELL", "AUS"])
    anzahl = lcdlib.counter("ANZAHL", 5, 0, 50)

    lcdlib.status([("LICHT", "AN" if licht else "AUS"),
                   ("MODUS", modus),
                   ("ANZAHL", anzahl)], title="ERGEBNIS")
    lcdlib.battery(80)
    lcdlib.wait_ok()

    lcdlib.clear()
    lauf = lcdlib.ScrollText("DIES IST EIN LANGER LAUFTEXT AUF DEM LCD", row=1)
    for _ in range(200):
        lauf.update()
        time.sleep(0.02)
else:
    lcdlib.error("ABGEBROCHEN", seconds=2)
