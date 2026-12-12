"""
Hilfsprogramm für tests/test_web_simulator.py: führt tools/web/lauf.py (die
Laufzeit der Simulator-Webseite) mit einer Test-Brücke statt des Browsers aus.

Liest JSON von stdin: {"code", "aufbau", "plan": [[ms, eingabe], ...], "ende": ms}
Schreibt nach der Zeile "=====ERGEBNIS=====" JSON mit Ergebnis und allen Bildern.
Läuft in einem eigenen Prozess, weil lauf.py Module (machine, time) austauscht.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "web"))
sys.path.insert(0, ROOT)

import lauf  # noqa: E402


class TestBruecke(lauf.Bruecke):
    """Uhr läuft nur, wenn das Programm wartet (plus ein winziges Stück pro Abfrage)."""

    def __init__(self, plan, ende):
        self.t = 0.0
        self.plan = sorted(plan, key=lambda x: x[0])
        self.ende = ende
        self.bilder = []

    def jetzt_ms(self):
        self.t += 0.005
        return self.t

    def warten(self, ms):
        self.t += max(ms, 0.5)

    def eingaben(self):
        out = []
        while self.plan and self.plan[0][0] <= self.t:
            out.append(self.plan.pop(0)[1])
        return out

    def zeigen(self, text):
        self.bilder.append([round(self.t), json.loads(text)])

    def stopp(self):
        return self.ende is not None and self.t >= self.ende


def main():
    auftrag = json.load(sys.stdin)
    lauf.BR = TestBruecke(auftrag.get("plan", []), auftrag.get("ende"))
    erg = lauf.starten(auftrag["code"], auftrag["aufbau"])
    schrift = json.loads(lauf.schrift())
    sys.stdout.flush()
    print("=====ERGEBNIS=====")
    print(json.dumps({"erg": erg, "bilder": lauf.BR.bilder, "zeichen": len(schrift),
                      "dateien": sorted(os.listdir("."))}))


if __name__ == "__main__":
    main()
