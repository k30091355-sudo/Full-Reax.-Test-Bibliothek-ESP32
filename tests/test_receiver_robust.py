# Robustheit des PC-Empfängers gegen kaputte und bösartige Daten
import json
import socket

from test_transfer_sd import read_csv, receiver, server  # noqa: F401


def talk(port, payload, expect_reply=True):
    with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
        s.sendall(payload)
        if not expect_reply:
            return b""
        return s.recv(64)


def good(port, temp=21.5, device="ESP"):
    msg = {"device": device, "keys": ["Temperatur"], "data": {"Temperatur": temp}}
    return talk(port, (json.dumps(msg) + "\n").encode())


def test_garbage_is_rejected_and_server_survives(server):  # noqa: F811
    p = server["port"]
    assert talk(p, b"das ist kein json\n").startswith(b"ERR")
    assert talk(p, b"[1, 2, 3]\n").startswith(b"ERR")
    assert talk(p, b'{"data": [1, 2]}\n').startswith(b"ERR")
    assert talk(p, b'{"data": {"a": 1}, "keys": "a"}\n').startswith(b"ERR")
    assert talk(p, b"\xff\xfe\x00\n").startswith(b"ERR")
    assert talk(p, b"x" * (70 * 1024)).startswith(b"ERR")     # ohne Zeilenende
    talk(p, b"", expect_reply=False)                          # leere Verbindung
    assert good(p).startswith(b"OK")
    rows = read_csv(server["file"])
    assert len(rows) == 2 and rows[1][2] == "21,5"


def test_excel_formula_injection_is_neutralised(server):  # noqa: F811
    p = server["port"]
    assert good(p, temp="=HYPERLINK(\"http://x\")", device="=1+1").startswith(b"OK")
    assert good(p, temp="-12,5").startswith(b"OK")            # Zahl bleibt Zahl
    rows = read_csv(server["file"])
    assert rows[1][2] == "'=HYPERLINK(\"http://x\")"
    assert rows[2][2] == "-12,5"


def test_safe_text():
    assert receiver.safe_text("=A1") == "'=A1"
    assert receiver.safe_text("@SUM(1)") == "'@SUM(1)"
    assert receiver.safe_text("+49 123") == "'+49 123"
    assert receiver.safe_text("-3.5") == "-3.5"
    assert receiver.safe_text("Hallo") == "Hallo"
