# 59 – Nachtlicht: Wird es dunkel, geht die LED an. Schwelle mit ↑/↓ einstellen.
#
# Lichtsensor (LDR): ein Bein an 3V3, anderes Bein an GPIO 34 und über
# 10 kΩ an GND (hell = hoher Wert).  LED mit 220 Ω an GPIO 16.
# Stoppen: in Thonny auf den roten Stopp-Knopf.
from machine import ADC, Pin
import lcdlib

licht = ADC(Pin(34))
licht.atten(ADC.ATTN_11DB)
led = Pin(16, Pin.OUT)

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

schwelle = 30                                   # unter 30 % = dunkel
lcdlib.print_center(0, "NACHTLICHT")

while True:
    if lcdlib.button_pressed("up"):
        schwelle = min(100, schwelle + 5)
    if lcdlib.button_pressed("down"):
        schwelle = max(0, schwelle - 5)
    hell = licht.read_u16() * 100 // 65535
    if hell < schwelle:
        led.on()
    else:
        led.off()
    lcdlib.print_line(1, "Licht:    {:3d} %".format(hell))
    lcdlib.print_line(2, "Schwelle: {:3d} %".format(schwelle))
    lcdlib.print_line(3, "LED AN" if hell < schwelle else "LED aus")
    lcdlib.sleep_ms(100)
