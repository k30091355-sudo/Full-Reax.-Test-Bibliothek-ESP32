# 24 – Lauftext über zwei OLEDs (geht auch mit einem)
#
# Der Text läuft von rechts nach links – bei zwei OLEDs nahtlos vom rechten
# aufs linke. Emojis im Text: {name}, z. B. {herz} oder {glücklich}.
from lcdlib import oled

oled.scroll_text("Hallo! Das ist ein Lauftext {glücklich}")

# größer, schneller, zweimal
oled.scroll_text("GEWONNEN {pokal}", size=4, step=4, loops=2)

# oben eine feste Zeile, darunter Lauftext
oled.clear()
oled.print_line(0, "Neue Nachricht:", align="center")
oled.scroll_text("Bestzeit 231 ms {stern} {herz}", y=24, size=3)
