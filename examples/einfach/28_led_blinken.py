# 28 – LED blinken lassen (kein LCD nötig)
#
# LED: GPIO 16 -> 220 Ω -> LED + (langes Bein),  LED − -> GND
from time import sleep
from machine import Pin

led = Pin(16, Pin.OUT)

for i in range(10):          # 10-mal blinken
    led.on()
    sleep(0.5)
    led.off()
    sleep(0.5)
    print("Blink", i + 1)

print("Fertig!")
