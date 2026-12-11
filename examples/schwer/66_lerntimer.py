# 66 – Lern-Timer: Lernzeit und Pause im Wechsel (wie die Pomodoro-Methode)
#
# Im Menü Zeiten einstellen, dann "Start". Das OLED zeigt, was gerade dran ist,
# das LCD die Restzeit.  Während es läuft:  OK = Pause/weiter,  ← = Abbruch.
# LCD + OLED an SDA 21 / SCL 22, Piezo an GPIO 4, Tasten wie immer.
import lcdlib
from lcdlib import oled, piezo

PIEZO = 4

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)


def abschnitt(name, minuten, emoji):
    """Eine Lern- oder Pausenzeit herunterzählen. False = abgebrochen."""
    oled.emoji(emoji)
    timer = lcdlib.Timer(countdown_s=minuten * 60)
    timer.start()
    angehalten = False
    lcdlib.clear()
    lcdlib.print_center(0, name)
    lcdlib.print_line(3, "OK=Pause  ←=Abbruch")
    while not timer.finished():
        if lcdlib.button_pressed("ok"):
            angehalten = not angehalten
            if angehalten:
                timer.stop()
            else:
                timer.start()
        if lcdlib.button_pressed("left"):
            if lcdlib.confirm("Abbrechen?", default=False):
                return False
            lcdlib.clear()
            lcdlib.print_center(0, name)
            lcdlib.print_line(3, "OK=Pause  ←=Abbruch")
        lcdlib.print_center(1, timer.text() + ("  PAUSE" if angehalten else ""))
        gesamt = minuten * 60
        lcdlib.progress(gesamt - timer.remaining_ms() // 1000, gesamt, row=2,
                        show_percent=False)
        lcdlib.sleep_ms(200)
    piezo.melodie(PIEZO, "G5:8 E5:8 C5:4")
    return True


def starten():
    runden = menu.get_value("Runden")
    for nr in range(1, runden + 1):
        if not abschnitt("LERNEN {}/{}".format(nr, runden), menu.get_value("Lernen"),
                         "stoppuhr"):
            break
        if nr == runden:                           # geschafft!
            oled.scroll_text("Super gemacht {pokal}", loops=1)
            lcdlib.message("Alles geschafft!", seconds=3)
            break
        if not abschnitt("PAUSE", menu.get_value("Pause"), "cool"):
            break
    oled.clear()


menu = lcdlib.Menu("LERN-TIMER")
menu.add("Start", starten)
menu.add_range("Lernen", 25, 5, 90, step=5, unit=" min")
menu.add_range("Pause", 5, 1, 30, unit=" min")
menu.add_range("Runden", 4, 1, 10)
oled.emoji("glücklich")
menu.run()
