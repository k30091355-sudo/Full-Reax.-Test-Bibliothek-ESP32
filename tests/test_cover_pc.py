# Tests: PC-Programme receiver.py und send_test.py (Kommandozeile, Sonderfälle).
import json
import os
import socket
import sys
import threading

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pc"))
import receiver  # noqa: E402
import send_test  # noqa: E402


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def test_load_config_from_args_and_file(tmp_path):
    cfgfile = tmp_path / "c.json"
    cfgfile.write_text(json.dumps({"port": 6000, "decimal": "."}), encoding="utf-8")
    cfg = receiver.load_config(["--config", str(cfgfile), "--host", "127.0.0.1",
                                "--file", "x.csv", "--columns", "A, B,,C",
                                "--add-new-columns"])
    assert cfg["port"] == 6000 and cfg["decimal"] == "."
    assert cfg["host"] == "127.0.0.1" and cfg["file"] == "x.csv"
    assert cfg["columns"] == ["A", "B", "C"] and cfg["add_new_columns"] is True


def test_main_reports_busy_port(tmp_path, capsys):
    busy = socket.socket()
    busy.bind(("127.0.0.1", 0))
    busy.listen(1)
    port = busy.getsockname()[1]
    try:
        with pytest.raises(SystemExit):
            receiver.main(["--host", "127.0.0.1", "--port", str(port),
                           "--file", str(tmp_path / "a.csv")])
    finally:
        busy.close()
    assert "schon belegt" in capsys.readouterr().out


def test_main_ctrl_c(monkeypatch, tmp_path, capsys):
    def stop(cfg):
        raise KeyboardInterrupt
    monkeypatch.setattr(receiver, "serve", stop)
    receiver.main(["--file", str(tmp_path / "a.csv")])
    assert "Beendet" in capsys.readouterr().out


def test_existing_file_keeps_its_columns_and_formats(tmp_path, capsys):
    path = tmp_path / "d.csv"
    path.write_text("﻿Datum;Uhrzeit;X;Y\n", encoding="utf-8")
    cfg = dict(receiver.DEFAULTS, file=str(path), columns=["Andere"])
    store = receiver.CsvStore(cfg)
    assert store.columns == ["Datum", "Uhrzeit", "X", "Y"]
    assert "andere Spalten" in capsys.readouterr().out
    assert store._format(True) == "1" and store._format([1, 2]) == "[1, 2]"


def test_verbose_server_and_send_test_main(tmp_path, monkeypatch, capsys):
    port = free_port()
    cfg = dict(receiver.DEFAULTS, host="127.0.0.1", port=port, file=str(tmp_path / "m.csv"))
    monkeypatch.setattr(receiver, "local_ips", lambda: ["192.168.0.2"])
    stop, ready = threading.Event(), threading.Event()
    t = threading.Thread(target=receiver.serve, args=(cfg, stop, ready, True), daemon=True)
    t.start()
    ready.wait(5)
    try:
        # Leerzeile wird übersprungen, danach ein gültiger Datensatz
        with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
            s.sendall(b"\n" + json.dumps({"keys": ["A"], "data": {"A": 1}}).encode() + b"\n")
            assert s.recv(16).startswith(b"OK")
        monkeypatch.setattr(sys, "argv", ["send_test.py", "--port", str(port), "--count", "2"])
        send_test.main()
    finally:
        stop.set()
        t.join(3)
    out = capsys.readouterr().out
    assert "Empfänger läuft" in out and "192.168.0.2" in out
    assert out.count("-> OK") == 2


def test_local_ips_returns_list():
    assert isinstance(receiver.local_ips(), list)


class TimeoutConn:
    def __init__(self, exc):
        self.exc = exc

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def settimeout(self, t):
        pass

    def recv(self, n):
        raise self.exc


def test_handle_client_timeout_and_oserror(tmp_path, capsys):
    store = receiver.CsvStore(dict(receiver.DEFAULTS, file=str(tmp_path / "x.csv")))
    receiver.handle_client(TimeoutConn(socket.timeout()), ("1.2.3.4", 1), store)
    receiver.handle_client(TimeoutConn(OSError("weg")), ("1.2.3.4", 1), store)
    assert "Verbindungsfehler" in capsys.readouterr().out
