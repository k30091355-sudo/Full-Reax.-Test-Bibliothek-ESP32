# Tests: SD-Karte – Fehlerfälle und Sonderwege (Ordner-Modus am PC).
import pytest

from lcdlib.sd import files


@pytest.fixture
def card(tmp_path):
    from lcdlib import sd
    sd.deinit()
    sd.init(folder=str(tmp_path / "sd"))
    yield sd
    sd.deinit()


def boom(code):
    def f(*a, **k):
        raise OSError(code)
    return f


def test_sd_oserror_paths(card, capsys, monkeypatch):
    sd = card
    sd.write("a.txt", "1\n2\n3\n")
    sd.mkdir("d")
    sd.write("d/x.txt", "x")
    assert sd.read("a.txt", offset=2) == "2\n3\n"
    assert list(sd.read_lines("fehlt.txt")) == []
    assert sd.rename("fehlt.txt", "b.txt") is False
    monkeypatch.setattr(files.os, "stat", boom(5))
    assert sd.is_dir("a.txt") is False and sd.size("a.txt") == -1
    monkeypatch.undo()
    monkeypatch.setattr(files, "open", boom(30), raising=False)
    assert sd.create("neu.txt") is False
    assert sd.read("a.txt") is None
    assert sd.count_lines("a.txt") == 0
    assert sd.copy("a.txt", "b.txt") is False
    monkeypatch.undo()
    monkeypatch.setattr(files.os, "remove", boom(13))
    assert sd.delete("a.txt") is False
    monkeypatch.undo()
    monkeypatch.setattr(files.os, "rename", boom(5))
    assert sd.rename("a.txt", "z.txt") is False
    monkeypatch.undo()
    monkeypatch.setattr(files.os, "mkdir", boom(28))
    assert sd.mkdir("e/f") is False
    monkeypatch.undo()
    monkeypatch.setattr(files.os, "rmdir", boom(39))
    assert sd.rmdir("d", recursive=True) is False
    monkeypatch.undo()
    out = capsys.readouterr().out
    for word in ("schreibgeschützt", "Zugriff verweigert", "voll", "nicht leer"):
        assert word in out


def test_sd_read_too_big(card, capsys, monkeypatch):
    sd = card
    sd.write("a.txt", "x")

    class F:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, *a):
            raise MemoryError()
    monkeypatch.setattr(files, "open", lambda *a, **k: F(), raising=False)
    assert sd.read("a.txt") is None
    assert "zu groß" in capsys.readouterr().out


def test_sd_manager_misc(card):
    sd = card
    from lcdlib.sd import manager
    r = manager.state["root"]
    assert sd.path(r + "/x.txt") == r + "/x.txt"
    assert sd.format_size(500) == "500 B"
    assert sd.format() is False                 # ohne LCD: nur Hinweis


def test_sd_format_second_question(card, rig):
    rig.keys("left", "ok", "ok")                # JA, dann NEIN (Standard)
    assert card.format() is False


def test_csv_odd_values(card):
    sd = card
    sd.write("roh.csv", "﻿A;B\n\"x\"\"y\";1\n\n")
    f = sd.CSVFile("roh.csv")
    assert f.columns == ["A", "B"]
    rows = list(f.rows())
    assert rows == [{"A": 'x"y', "B": 1}]
    assert list(f.rows(as_dict=False)) == [['x"y', 1]]
    g = sd.CSVFile("neu.csv")
    g.add({"Wert": True, "Leer": None})
    g.add([1, 2, 3])
    lines = sd.read("neu.csv").splitlines()
    assert lines[0] == "Datum;Uhrzeit;Wert;Leer"
    assert lines[1].endswith(";1;") and lines[2] == "1;2;3"


def test_sd_ui_viewer_and_empty_folder(card, rig):
    sd = card
    sd.mkdir("leer")
    rig.keys("ok", "left", "left")              # in leeren Ordner, raus, Ende
    assert sd.choose_file() is None
    sd.write("t.txt", "\n".join("ZEILE {} ".format(i) + "X" * 30 for i in range(10)))
    shots = []
    rig.keys("down", "down", "down", "up", "up", "up", "up", "right",
             lambda: shots.append(rig.screen()), "left", "left", "x", "left")
    sd.show_file("t.txt")
    assert shots[0][0].startswith("E 0 X") or shots[0][0].startswith("E 1 X")
    rig.keys("ok")
    sd.show_file("fehlt.txt")
    import lcdlib
    from lcdlib.sd import ui
    old = lcdlib.input_text
    lcdlib.input_text = lambda *a, **k: None     # Eingabe abgebrochen
    try:
        assert ui.input_filename() is None
    finally:
        lcdlib.input_text = old
    v = ui.TextViewer("t.txt")
    assert v.handle("left", "repeat") is False and v.handle("x", "press") is False
