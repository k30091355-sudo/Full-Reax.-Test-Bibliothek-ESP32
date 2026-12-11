# 43 – Stoppuhr: OK = Start/Stopp,  ← = auf null
#
# Stoppen: in Thonny auf den roten Stopp-Knopf.
import lcdlib

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

uhr = lcdlib.Timer()
laeuft = False

lcdlib.print_center(0, "STOPPUHR")
lcdlib.print_line(3, "OK=Start/Stop  ←=0")

while True:
    if lcdlib.button_pressed("ok"):
        if laeuft:
            uhr.stop()
        else:
            uhr.start()
        laeuft = not laeuft
    if lcdlib.button_pressed("left"):
        uhr.stop()
        uhr.reset()
        laeuft = False
    ms = uhr.elapsed_ms()
    zehntel = (ms // 100) % 10
    lcdlib.print_center(1, uhr.text() + "," + str(zehntel))
    lcdlib.print_center(2, "läuft" if laeuft else "angehalten")
    lcdlib.sleep_ms(20)
