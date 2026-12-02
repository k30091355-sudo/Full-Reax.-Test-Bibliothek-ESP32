# tools/fake_network.py
# Ersatz für das MicroPython-Modul "network" (WLAN) am PC.
# Verhalten steuerbar über die Klassenvariablen von WLAN.

STA_IF = 0
AP_IF = 1
STAT_IDLE = 1000
STAT_CONNECTING = 1001
STAT_GOT_IP = 1010
STAT_NO_AP_FOUND = 201
STAT_WRONG_PASSWORD = 202
STAT_CONNECT_FAIL = 203


class WLAN:
    connect_after_polls = 2     # so oft isconnected() fragen, bis "verbunden"
    will_connect = True
    fail_status = None          # z. B. STAT_WRONG_PASSWORD
    busy = False                # connect() wirft OSError wie beim ESP32
    ip = "192.168.178.77"
    _instance_state = {"active": False, "connected": False, "polls": 0, "ssid": None}

    def __init__(self, iface=STA_IF):
        self.s = WLAN._instance_state

    def active(self, on=None):
        if on is None:
            return self.s["active"]
        self.s["active"] = bool(on)

    def connect(self, ssid, password):
        if WLAN.busy:
            WLAN.busy = False
            raise OSError("Wifi Internal Error")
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

    def status(self):
        if WLAN.fail_status is not None and self.s["ssid"]:
            return WLAN.fail_status
        return STAT_GOT_IP if self.s["connected"] else STAT_CONNECTING

    def ifconfig(self):
        return (WLAN.ip, "255.255.255.0", "192.168.178.1", "192.168.178.1")

    def disconnect(self):
        self.s["connected"] = False
        self.s["ssid"] = None


def reset():
    WLAN._instance_state.update(active=False, connected=False, polls=0, ssid=None)
    WLAN.will_connect = True
    WLAN.fail_status = None
    WLAN.busy = False
