# tools/fake_network.py
# Ersatz für das MicroPython-Modul "network" (WLAN) am PC.
# Verhalten steuerbar über die Klassenvariablen von WLAN.

STA_IF = 0
AP_IF = 1


class WLAN:
    connect_after_polls = 2     # so oft isconnected() fragen, bis "verbunden"
    will_connect = True
    ip = "192.168.178.77"
    _instance_state = {"active": False, "connected": False, "polls": 0, "ssid": None}

    def __init__(self, iface=STA_IF):
        self.s = WLAN._instance_state

    def active(self, on=None):
        if on is None:
            return self.s["active"]
        self.s["active"] = bool(on)

    def connect(self, ssid, password):
        self.s["ssid"] = ssid
        self.s["polls"] = 0

    def isconnected(self):
        if self.s["connected"]:
            return True
        if self.s["ssid"] and WLAN.will_connect:
            self.s["polls"] += 1
            if self.s["polls"] >= WLAN.connect_after_polls:
                self.s["connected"] = True
        return self.s["connected"]

    def ifconfig(self):
        return (WLAN.ip, "255.255.255.0", "192.168.178.1", "192.168.178.1")

    def disconnect(self):
        self.s["connected"] = False
        self.s["ssid"] = None


def reset():
    WLAN._instance_state.update(active=False, connected=False, polls=0, ssid=None)
    WLAN.will_connect = True
