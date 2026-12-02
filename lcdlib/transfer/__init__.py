# lcdlib.transfer – Messdaten per WLAN an den Computer senden.
#
#   import lcdlib.transfer as transfer
#   transfer.connect("MeinWLAN", "passwort")
#   transfer.send(ip="192.168.178.50", port=5000,
#                 data={"Temperatur": 22.5, "Luftfeuchtigkeit": 48})
#
# Am Computer läuft dazu:  python receiver.py   (Ordner pc/)
# Die Daten landen in einer CSV-Datei, die Excel direkt öffnen kann.

from .wifi import connect, is_connected, ip, disconnect, sync_time
from .client import (configure, send, auto, AutoSender, send_on_button,
                     get_last_error)
