# Tests: WLAN/Transfer – Sonderfälle mit Ersatz-Modulen.
import sys
import types

from tools import fake_network

sys.modules["network"] = fake_network

from lcdlib.transfer import client, wifi  # noqa: E402


class BrokenWLAN:
    def isconnected(self):
        raise OSError("weg")

    def disconnect(self):
        raise OSError("weg")

    def status(self):
        raise OSError("weg")


def test_wifi_helpers_survive_errors():
    wifi._wlan[0] = BrokenWLAN()
    try:
        assert wifi.is_connected() is False
        assert wifi.ip() is None
        wifi.disconnect()
    finally:
        wifi._wlan[0] = None
    assert wifi._failed(BrokenWLAN()) is None
    assert wifi._failed(object()) is None


def test_wifi_disconnect_errors_during_connect(rig, monkeypatch):
    fake_network.reset()
    wifi._wlan[0] = None
    fake_network.WLAN.busy = True
    fake_network.WLAN.will_connect = False

    def bad_disconnect(self):
        raise OSError("x")
    monkeypatch.setattr(fake_network.WLAN, "disconnect", bad_disconnect)
    assert wifi.connect("NETZ", "pw", timeout_s=1) is None
    monkeypatch.undo()
    fake_network.reset()
    wifi._wlan[0] = None


def test_sync_time_with_ntp(monkeypatch):
    fake = types.ModuleType("ntptime")
    fake.settime = lambda: None
    monkeypatch.setitem(sys.modules, "ntptime", fake)
    assert wifi.sync_time(1) is True


class FakeSock:
    reply = b"OK\n"

    def __init__(self):
        self.out = b""

    def settimeout(self, t):
        pass

    def connect(self, addr):
        pass

    def write(self, b):
        self.out += b

    def recv(self, n):
        return FakeSock.reply

    def close(self):
        raise OSError("schon zu")


def test_send_without_sendall_and_odd_values(monkeypatch, capsys):
    fake = types.SimpleNamespace(getaddrinfo=lambda ip, port: [(0, 0, 0, "", (ip, port))],
                                 socket=FakeSock)
    monkeypatch.setattr(client, "socket", fake)
    client.configure(ip="10.0.0.1", port=5000, device="TEST", timeout=2)
    assert client.send(data={"a": [1, float("nan")], "b": bytes([0xff]), "c": object()})
    FakeSock.reply = b"NEIN"
    assert client.send(data={"a": 1}) is False
    assert "Antwort" in client.get_last_error()
    FakeSock.reply = b"OK\n"
    client._cfg["ip"] = None
    assert client.send(data={"a": 1}) is False
    assert "Keine Ziel-IP" in capsys.readouterr().out


def test_auto_sender_counts_and_switches(monkeypatch):
    results = iter([False, True])
    monkeypatch.setattr(client, "send", lambda *a, **k: next(results))
    seen = []
    a = client.auto(1, lambda: {"x": 1}, on_result=seen.append)
    a.stop()
    assert a.update() is None
    a.start()
    assert a.update() is False and a.failed == 1
    assert a.send_now() is True and a.sent == 1
    assert seen == [False, True]


def test_send_on_button_shows_message(rig, monkeypatch):
    import lcdlib
    monkeypatch.setattr(client, "send", lambda *a, **k: True)
    client.send_on_button("ok", lambda: {"x": 1})
    shots = []
    monkeypatch.setattr(lcdlib, "message", lambda t, *a, **k: shots.append(t))
    lcdlib.press("ok")
    lcdlib.update()
    assert shots == ["GESENDET"]
