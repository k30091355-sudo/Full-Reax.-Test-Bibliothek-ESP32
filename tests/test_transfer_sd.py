# Tests: WLAN-Transfer mit echtem receiver.py (lokal) und SD-Modul (Ordner-Modus)
import csv
import os
import socket
import sys
import threading

import pytest

import lcdlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pc"))
import receiver  # noqa: E402


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


@pytest.fixture
def server(tmp_path):
    port = free_port()
    cfg = dict(receiver.DEFAULTS)
    cfg.update(host="127.0.0.1", port=port, file=str(tmp_path / "messdaten.csv"),
               columns=["Datum", "Uhrzeit", "Temperatur", "Luftfeuchtigkeit", "Spannung"])
    stop = threading.Event()
    ready = threading.Event()
    t = threading.Thread(target=receiver.serve, args=(cfg, stop, ready, False), daemon=True)
    t.start()
    ready.wait(5)
    yield cfg
    stop.set()
    t.join(3)


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f, delimiter=";"))


def test_send_to_receiver_creates_excel_csv(server):
    from lcdlib import transfer
    ok = transfer.send(ip="127.0.0.1", port=server["port"],
                       data={"Temperatur": 22.5, "Luftfeuchtigkeit": 48})
    assert ok
    transfer.configure(ip="127.0.0.1", port=server["port"])
    assert transfer.send(Temperatur=21.0, Spannung=3.7, Unbekannt=1)
    rows = read_csv(server["file"])
    assert rows[0] == ["Datum", "Uhrzeit", "Temperatur", "Luftfeuchtigkeit", "Spannung"]
    assert rows[1][2:] == ["22,5", "48", ""]
    assert rows[2][2:] == ["21,0", "", "3,7"]
    assert len(rows[1][0]) == 10 and rows[1][1].count(":") == 2


def test_send_fails_cleanly_without_server():
    from lcdlib import transfer
    assert transfer.send(ip="127.0.0.1", port=free_port(), data={"x": 1}, timeout=1) is False
    assert "fehlgeschlagen" in transfer.get_last_error()


def test_auto_sender(server, rig):
    from lcdlib import transfer
    n = [0]

    def data():
        n[0] += 1
        return [("Temperatur", 20 + n[0])]
    auto = transfer.auto(10, data, ip="127.0.0.1", port=server["port"])
    assert auto.update() is True          # sofort beim ersten Mal
    assert auto.update() is None          # Intervall noch nicht vorbei
    rig.clock.t += 10000
    assert auto.update() is True
    assert auto.sent == 2
    assert len(read_csv(server["file"])) == 3


def test_receiver_auto_columns_and_new_columns(tmp_path):
    cfg = dict(receiver.DEFAULTS)
    cfg.update(file=str(tmp_path / "a.csv"), add_new_columns=True)
    store = receiver.CsvStore(cfg)
    store.add({"keys": ["A", "B"], "data": {"A": 1, "B": 2.5}}, "1.2.3.4")
    store.add({"keys": ["A", "C"], "data": {"A": 3, "C": "x"}}, "1.2.3.4")
    rows = read_csv(cfg["file"])
    assert rows[0] == ["Datum", "Uhrzeit", "A", "B", "C"]
    assert rows[1][2:] == ["1", "2,5", ""]
    assert rows[2][2:] == ["3", "", "x"]


def test_send_on_button(server, rig):
    from lcdlib import transfer
    transfer.send_on_button("ok", lambda: {"Temperatur": 1.5},
                            ip="127.0.0.1", port=server["port"], show=False)
    lcdlib.press("ok")
    lcdlib.update()
    assert read_csv(server["file"])[1][2] == "1,5"


# ------------------------------------------------------------------ SD
@pytest.fixture
def card(tmp_path):
    from lcdlib import sd
    sd.deinit()
    sd.init(folder=str(tmp_path / "sd"))
    yield sd
    sd.deinit()


def test_sd_file_functions(card):
    sd = card
    assert not sd.exists("a.txt")
    assert sd.create("a.txt")
    assert not sd.create("a.txt")
    sd.write("a.txt", "Hallo\n")
    sd.append("a.txt", "Welt", newline=True)
    assert sd.read("a.txt") == "Hallo\nWelt\n"
    assert list(sd.read_lines("a.txt")) == ["Hallo", "Welt"]
    assert sd.count_lines("a.txt") == 2
    assert sd.tail("a.txt", 1) == ["Welt"]
    assert sd.size("a.txt") == 11
    sd.copy("a.txt", "b.txt")
    assert sd.rename("b.txt", "c.txt")
    sd.mkdir("daten/2026")
    assert sd.is_dir("daten/2026")
    assert sd.listdir() == ["a.txt", "c.txt", "daten"]
    assert ("daten", True, sd.listdir("", True)[2][2]) == sd.listdir("", True)[2]
    assert sd.delete("c.txt")
    assert sd.rmdir("daten", recursive=True)
    assert sd.listdir() == ["a.txt"]
    i = sd.info()
    assert i["total"] > 0 and 0 <= i["percent"] <= 100
    assert sd.format_size(1536) == "1.5 KB"
    assert sd.read("fehlt.txt") is None
    assert sd.path("x.csv").endswith("/sd/x.csv")


def test_sd_csv_for_excel(card):
    sd = card
    log = sd.CSVFile("messung.csv", ["Datum", "Uhrzeit", "Temperatur", "Notiz"])
    log.add({"Temperatur": 22.5, "Notiz": "Fenster; offen"})
    log.add({"Temperatur": -1.0})
    sd.log("messung.csv", {"Temperatur": 3})
    text = sd.read("messung.csv")
    assert text.splitlines()[0] == "Datum;Uhrzeit;Temperatur;Notiz"
    assert ";22,5;\"Fenster; offen\"" in text
    rows = list(sd.CSVFile("messung.csv").rows())
    assert rows[0]["Temperatur"] == 22.5 and rows[0]["Notiz"] == "Fenster; offen"
    assert rows[1]["Temperatur"] == -1.0 and rows[2]["Temperatur"] == 3
    assert log.last(1)[0]["Temperatur"] == 3


def test_sd_choose_and_show_file(card, rig):
    sd = card
    sd.write("eins.csv", "a;b\n1;2\n")
    sd.mkdir("ordner")
    sd.write("ordner/zwei.txt", "\n".join("ZEILE {}".format(i) for i in range(10)))
    # Ordner öffnen, Datei wählen
    rig.keys("down", "ok", "ok")
    assert sd.choose_file() == "ordner/zwei.txt"
    rig.keys("down", "ok", "left", "ok")      # in den Ordner, mit ← wieder hinaus
    assert sd.choose_file() == "eins.csv"
    rig.keys("ok")
    assert sd.choose_file(ending=".csv") == "eins.csv"
    shots = []
    rig.keys("down", "down", lambda: shots.append(rig.screen()), "ok")
    sd.show_file("ordner/zwei.txt")
    assert shots[0][0].startswith("ZEILE 2")
    sd.show_info()
    assert rig.screen()[0].strip() == "SD-KARTE"


def test_sd_format_needs_confirmation(card, rig):
    rig.keys("ok")          # Standard NEIN
    assert card.format() is False


def test_sd_not_started_error():
    from lcdlib import sd
    from lcdlib.core.errors import LCDError
    sd.deinit()
    with pytest.raises(LCDError):
        sd.exists("x")


def test_sd_friendly_errors(tmp_path, capsys, monkeypatch):
    from lcdlib import sd
    from lcdlib.sd import files
    sd.deinit()
    sd.init(folder=str(tmp_path / "karte"))
    assert sd.write("fehlt/x.txt", "a") is False
    assert "nicht gefunden" in capsys.readouterr().out
    assert sd.copy("gibtsnicht.txt", "b.txt") is False
    assert sd.write("a.txt", "1") and sd.write("b.txt", "2")
    assert sd.rename("a.txt", "b.txt") is False
    assert "existiert schon" in capsys.readouterr().out
    assert sd.listdir("keinordner") == []

    def full(*a, **k):
        raise OSError(28)
    monkeypatch.setattr(files, "open", full, raising=False)
    assert sd.append("c.txt", "x") is False
    assert "voll" in capsys.readouterr().out
    monkeypatch.undo()
    sd.deinit()


def test_send_nan_and_odd_values(server):
    from lcdlib import transfer
    ok = transfer.send(ip="127.0.0.1", port=server["port"],
                       data=[("Temperatur", float("nan")), ("Luftfeuchtigkeit", b"48"),
                             ("Spannung", float("inf"))])
    assert ok, transfer.get_last_error()
    row = read_csv(server["file"])[-1]
    assert row[2:] == ["", "48", ""]
    assert transfer.send(ip="127.0.0.1", port=server["port"], data=42) is False
    assert "dict" in transfer.get_last_error()
