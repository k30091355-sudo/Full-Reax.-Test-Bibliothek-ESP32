# lcdlib/sd/csv.py
# CSV-Dateien für Excel (Standard: Trennzeichen ";" und Dezimalkomma).
#
#   log = sd.CSVFile("messung.csv", ["Datum", "Uhrzeit", "Temperatur"])
#   log.add({"Temperatur": 22.5})      # Datum/Uhrzeit automatisch
#   for zeile in log.rows(): print(zeile)

from .manager import path, state as _sd
from .files import exists, size
from ..utils import timing

AUTO = ("Datum", "Uhrzeit")


def _fmt(v, decimal):
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, float):
        return str(v).replace(".", decimal)
    if v is None:
        return ""
    s = str(v)
    if '"' in s or ";" in s or "," in s or "\n" in s:
        s = '"' + s.replace('"', '""') + '"'
    return s


def split_line(line, delimiter):
    """Eine CSV-Zeile zerlegen (mit Anführungszeichen)."""
    out = []
    cur = ""
    quoted = False
    i = 0
    while i < len(line):
        c = line[i]
        if quoted:
            if c == '"':
                if i + 1 < len(line) and line[i + 1] == '"':
                    cur += '"'
                    i += 1
                else:
                    quoted = False
            else:
                cur += c
        elif c == '"':
            quoted = True
        elif c == delimiter:
            out.append(cur)
            cur = ""
        else:
            cur += c
        i += 1
    out.append(cur)
    return out


class CSVFile:
    def __init__(self, name, columns=None, delimiter=None, decimal=None):
        s = _sd["settings"]
        self.name = name
        self.delimiter = delimiter or s["csv_delimiter"]
        self.decimal = decimal or s["csv_decimal"]
        self.columns = list(columns) if columns else None
        if exists(name) and size(name) > 0:
            header = self.header()
            if header:
                self.columns = header
        elif self.columns:
            self._write_line(self.columns, "w")

    def _write_line(self, values, mode="a"):
        with open(path(self.name), mode) as f:
            f.write(self.delimiter.join(_fmt(v, self.decimal) for v in values) + "\n")

    def header(self):
        with open(path(self.name), "r") as f:
            line = f.readline()
        line = line.rstrip("\r\n")
        if line.startswith("﻿"):
            line = line[1:]
        return split_line(line, self.delimiter) if line else None

    def add(self, data):
        """Zeile anhängen. data: dict (Spaltenname -> Wert) oder Liste.
        Datum/Uhrzeit werden automatisch gefüllt."""
        if isinstance(data, (list, tuple)):
            self._write_line(data)
            return True
        if self.columns is None:
            keys = list(data.keys())
            self.columns = ["Datum", "Uhrzeit"] + [k for k in keys if k not in AUTO]
            self._write_line(self.columns, "w")
        t = timing.localtime()
        auto = {"Datum": timing.date_str(t), "Uhrzeit": timing.time_str(t)}
        row = []
        for c in self.columns:
            if c in data:
                row.append(data[c])
            elif c in auto:
                row.append(auto[c])
            else:
                row.append("")
        self._write_line(row)
        return True

    def rows(self, as_dict=True, numbers=True):
        """Alle Datenzeilen (Generator). numbers=True wandelt Zahlen um."""
        first = True
        with open(path(self.name), "r") as f:
            for line in f:
                line = line.rstrip("\r\n")
                if first:
                    first = False
                    continue
                if not line:
                    continue
                vals = split_line(line, self.delimiter)
                if numbers:
                    vals = [self._num(v) for v in vals]
                if as_dict and self.columns:
                    yield dict(zip(self.columns, vals))
                else:
                    yield vals

    def _num(self, v):
        try:
            if v and (v[0].isdigit() or v[0] == "-"):
                t = v.replace(self.decimal, ".") if self.decimal != "." else v
                if "." in t:
                    return float(t)
                return int(t)
        except ValueError:
            pass
        return v

    def last(self, count=1):
        out = []
        for r in self.rows():
            out.append(r)
            if len(out) > count:
                out.pop(0)
        return out


def log(name, data, columns=None):
    """Kurzform: Messwerte mit Datum/Uhrzeit an eine CSV-Datei anhängen."""
    return CSVFile(name, columns).add(data)
