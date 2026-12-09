# 64 – Rundenzeiten stoppen (z. B. Laufen, Rennbahn): OK = Start / nächste Runde
#
#   OK = Start bzw. Runde fertig     ← = Stopp
#   → = Rundenliste ansehen (wenn gestoppt)
# Die beste Runde aller Zeiten bleibt gespeichert.  Piezo an GPIO 4.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from time import ticks_ms, ticks_diff
import lcdlib
from lcdlib import piezo

PIEZO = 4

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

bestzeiten = lcdlib.Liste("Beste Runde")


def zeit(ms):
    """Millisekunden als Text "mm:ss,z" (z = Zehntel)."""
    s = ms // 1000
    return "{:02d}:{:02d},{}".format(s // 60, s % 60, (ms // 100) % 10)


def rundenliste(runden):
    if not runden:
        lcdlib.message("Noch keine Runden")
        return
    beste = min(runden)
    liste = lcdlib.Menu("RUNDEN", exit_on_left=True)
    for nr, ms in enumerate(runden):
        liste.add("{:2d}: {}{}".format(nr + 1, zeit(ms), " *" if ms == beste else ""))
    liste.add("Fertig", lambda: lcdlib.EXIT)
    liste.run()


runden = []
laeuft = False
start = rundenstart = ticks_ms()
lcdlib.clear()

while True:
    if lcdlib.button_pressed("ok"):
        jetzt = ticks_ms()
        if not laeuft:                          # Start
            laeuft = True
            runden = []
            start = rundenstart = jetzt
            piezo.piep(PIEZO, 80)
        else:                                   # Runde fertig
            runde = ticks_diff(jetzt, rundenstart)
            rundenstart = jetzt
            runden.append(runde)
            if len(bestzeiten) == 0 or runde < bestzeiten.min():
                bestzeiten.add(runde)
                piezo.melodie(PIEZO, "C5:16 G5:8")   # neuer Rekord
            else:
                piezo.piep(PIEZO, 60)
    if lcdlib.button_pressed("left") and laeuft:
        laeuft = False
        piezo.ton(PIEZO, 800, 300)
    if lcdlib.button_pressed("right") and not laeuft:
        rundenliste(runden)
        lcdlib.clear()

    if laeuft:
        jetzt = ticks_ms()
        lcdlib.print_line(0, "Runde {:2d}  {}".format(len(runden) + 1,
                                                     zeit(ticks_diff(jetzt, rundenstart))))
        lcdlib.print_line(1, "Gesamt    " + zeit(ticks_diff(jetzt, start)))
        lcdlib.print_line(3, "OK=Runde   ←=Stopp")
    else:
        lcdlib.print_line(0, "{} Runden".format(len(runden)) if runden else "BEREIT")
        lcdlib.print_line(1, "")
        lcdlib.print_line(3, "OK=Start  →=Liste")
    if runden:
        lcdlib.print_line(2, "Letzte    " + zeit(runden[-1]))
    elif len(bestzeiten) > 0:
        lcdlib.print_line(2, "Rekord    " + zeit(bestzeiten.min()))
    lcdlib.sleep_ms(20)
