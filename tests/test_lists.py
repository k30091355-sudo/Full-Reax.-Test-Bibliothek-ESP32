# Tests: dauerhaft gespeicherte Listen und Senden an Excel (je Liste eine Spalte)
import os

import pytest

import lcdlib
from lcdlib import lists as L
from test_transfer_sd import server, read_csv  # noqa: F401  (Fixture)


@pytest.fixture
def folder(tmp_path):
    L.set_folder(str(tmp_path / "listen"))
    yield tmp_path / "listen"
    L.set_folder(None)


def test_liste_speichert_dauerhaft(folder):
    z = lcdlib.Liste("Reaktionszeit")
    for v in (123, 7478, 734, 849, 236, 846):
        z.add(v)
    z.add(2.5)
    assert len(z) == 7
    z2 = lcdlib.Liste("Reaktionszeit")       # z. B. nach Neustart
    assert z2.values() == [123, 7478, 734, 849, 236, 846, 2.5]
    assert z2[0] == 123 and z2[-1] == 2.5
    assert z2.last(2) == [846, 2.5]
    assert z2.min() == 2.5 and z2.max() == 7478
    assert z2.average() == pytest.approx(sum(z2.values()) / 7)
    with pytest.raises(IndexError):
        z2[7]
    z2.clear()
    assert z2.values() == [] and len(lcdlib.Liste("Reaktionszeit")) == 0
    assert z2.average() is None and z2.min() is None


def test_namen_umlaute_und_liste_von_werten(folder):
    a = lcdlib.Liste("Größe mit Ä")
    a.add([1, 2, 3])
    b = lcdlib.Liste("Training 5")
    b.add("schnell\nzeile")                    # Zeilenumbruch wird Leerzeichen
    assert sorted(os.listdir(str(folder))) == ["Groesse_mit_Ae.txt", "Training_5.txt"]
    assert lcdlib.list_names() == ["Größe mit Ä", "Training 5"]
    assert b.values() == ["schnell zeile"]
    b.delete()
    assert lcdlib.list_names() == ["Größe mit Ä"]


def test_2000_eintraege(folder):
    z = lcdlib.Liste("Viele")
    for i in range(2000):
        z.add(i)
    z = lcdlib.Liste("Viele")
    assert z.count() == 2000 and z.sum() == sum(range(2000))


def test_send_lists_an_excel(folder, server, rig):
    a = lcdlib.Liste("Reaktion")
    for v in (123, 7478, 734, 849, 236, 846):
        a.add(v)
    b = lcdlib.Liste("Training")
    for v in range(250):                       # mehrere Pakete
        b.add(v)
    lcdlib.Liste("Leer")
    shots = []
    rig.keys(lambda: shots.append(rig.screen()))
    assert lcdlib.send_lists(ip="127.0.0.1", port=server["port"])
    assert any("GESENDET" in l for l in shots[0])
    rows = read_csv(os.path.join(os.path.dirname(server["file"]), "listen.csv"))
    assert rows[0] == ["Leer", "Reaktion", "Training"]
    assert [r[1] for r in rows[1:7]] == ["123", "7478", "734", "849", "236", "846"]
    assert rows[7][1] == "" and rows[250][2] == "249" and len(rows) == 251
    # nur bestimmte Listen, über transfer
    from lcdlib import transfer
    assert transfer.send_lists(ip="127.0.0.1", port=server["port"], lists=["Reaktion"], show=False)
    rows = read_csv(os.path.join(os.path.dirname(server["file"]), "listen.csv"))
    assert rows[0] == ["Reaktion"] and len(rows) == 7


def test_send_lists_fehler(folder, rig):
    rig.keys("ok")
    assert lcdlib.send_lists(ip="127.0.0.1", port=1) is False   # keine Listen
    lcdlib.Liste("A").add(1)
    assert lcdlib.send_lists(ip="127.0.0.1", port=1, show=False) is False
    from lcdlib import transfer
    assert "fehlgeschlagen" in transfer.get_last_error()


def test_ordner_auf_sd(tmp_path):
    from lcdlib import sd
    sd.init(folder=str(tmp_path / "karte"))
    try:
        assert L.folder() == str(tmp_path / "karte") + "/listen"
        lcdlib.Liste("X").add(5)
        assert os.path.exists(str(tmp_path / "karte" / "listen" / "X.txt"))
    finally:
        sd.deinit()
    assert L.folder() == "/listen"


def test_gleicher_dateiname_und_nach_delete(folder):
    a = lcdlib.Liste("Zeit 1")
    b = lcdlib.Liste("Zeit_1")                 # ergäbe denselben Dateinamen
    a.add(1)
    b.add(2)
    assert lcdlib.Liste("Zeit 1").values() == [1]
    assert lcdlib.Liste("Zeit_1").values() == [2]
    a.delete()
    a.add(5)                                   # nach delete() weiter benutzbar
    assert lcdlib.Liste("Zeit 1").values() == [5]
    assert sorted(lcdlib.list_names()) == ["Zeit 1", "Zeit_1"]


def test_listen_laden_sd_modul_nicht(monkeypatch):
    # Listen ohne SD-Karte dürfen den SD-Teil nicht mitladen (spart RAM).
    import sys
    for name in [m for m in sys.modules if m.startswith("lcdlib.sd")]:
        monkeypatch.delitem(sys.modules, name)
    assert L.folder() == "/listen"
    assert not [m for m in sys.modules if m.startswith("lcdlib.sd")]


def test_listen_auf_sd_karte(tmp_path):
    from lcdlib import sd
    sd.deinit()
    sd.init(folder=str(tmp_path / "sd"))
    try:
        assert L.folder() == sd.path("listen")
        z = lcdlib.Liste("Zeiten")
        z.add(5)
        assert os.path.exists(str(tmp_path / "sd" / "listen" / "Zeiten.txt"))
    finally:
        sd.deinit()
