# lcdlib/menus/form.py
# Eingabefelder und Formulare (mehrere Eingaben nacheinander).
#
#   form = lcdlib.Form("ANMELDUNG")
#   form.add_text("NAME", max_length=12)
#   form.add_number("ALTER", min_value=1, max_value=99)
#   form.add_option("FARBE", ["ROT", "GRÜN", "BLAU"])
#   werte = form.run()          # {"NAME": "MAX", "ALTER": 12, "FARBE": "ROT"}
#
# Navigation zwischen den Schritten:
#   <--  zurück zum vorherigen Bildschirm. Die Eingabe auf dem Bildschirm,
#        den man verlässt, wird dabei zurückgesetzt.
#        Beim ersten Schritt gibt es kein <-- (kein Bildschirm davor).
#   -->  nächster Schritt   (beim letzten Schritt: fertig)
# Bei Auswahlfeldern: ↑/↓ wählen, ← zurück (nicht im ersten Schritt), → oder OK weiter.

from .screen import Screen
from .keyboard import Keyboard, NumberKeyboard
from ..utils.text import center, truncate
from .. import state

ARROW = 0x7E


class OptionStep(Screen):
    """Auswahl aus mehreren Optionen als Formularschritt."""

    def __init__(self, title, options, index=0, labels=None, back=True):
        Screen.__init__(self)
        self.back = back                # False: ← tut nichts (kein Schritt davor)
        self.title = title
        self.options = list(options)
        self.labels = labels or [str(o) for o in self.options]
        self.index = index if 0 <= index < len(self.options) else 0
        self.top = 0

    def draw(self, lcd):
        r = lcd.renderer
        cols = lcd.cols
        r.text(0, 0, truncate(self.title, cols))
        n = lcd.rows - 1
        if n == 1:
            # 16x2: "<  ROT  >"
            label = truncate(self.labels[self.index], cols - 4)
            r.put(0, 1, 0x7F)
            r.text(2, 1, center(label, cols - 4))
            r.put(cols - 1, 1, ARROW)
            return
        if self.index < self.top:
            self.top = self.index
        elif self.index >= self.top + n:
            self.top = self.index - n + 1
        for line in range(n):
            i = self.top + line
            if i >= len(self.options):
                break
            if i == self.index:
                r.put(0, 1 + line, ARROW)
            r.text(2, 1 + line, truncate(self.labels[i], cols - 2))

    def handle(self, name, kind):
        if name == "up":
            self.index = (self.index - 1) % len(self.options)
            return True
        if name == "down":
            self.index = (self.index + 1) % len(self.options)
            return True
        if name == "left" and kind == "press":
            if not self.back:
                return False
            self.close(("prev", self.options[self.index]))
            return True
        if name in ("right", "ok") and kind == "press":
            self.close(("next", self.options[self.index]))
            return True
        return False


class Field:
    def __init__(self, kind, name, label=None, **opts):
        self.kind = kind
        self.name = name
        self.label = label or name
        self.opts = opts
        self.default = opts.pop("default", None)
        self.skip_if = opts.pop("skip_if", None)
        self.required = opts.pop("required", True)


class Form:
    def __init__(self, title=None, confirm=False, confirm_text="SPEICHERN?"):
        self.title = title
        self.fields = []
        self.values = {}
        self.confirm = confirm          # am Ende Zusammenfassung + JA/NEIN
        self.confirm_text = confirm_text
        self.cancelled = False

    # ------------------------------------------------ Felder
    def add_text(self, name, max_length=None, min_length=0, default="", label=None,
                 required=True, password=False, skip_if=None, space=True):
        """Textfeld (Buchstabentastatur)."""
        self.fields.append(Field("text", name, label, max_length=max_length,
                                 min_length=min_length, default=default,
                                 required=required, password=password,
                                 skip_if=skip_if, space=space))
        return self

    def add_number(self, name, min_value=None, max_value=None, max_length=None,
                   default=None, label=None, required=True, decimal=False,
                   skip_if=None):
        """Zahlenfeld (Zahlentastatur)."""
        self.fields.append(Field("number", name, label, min_value=min_value,
                                 max_value=max_value, max_length=max_length,
                                 default=default, required=required,
                                 decimal=decimal, skip_if=skip_if))
        return self

    def add_pin(self, name, length=4, label=None, skip_if=None):
        """PIN-Feld: nur Ziffern, verdeckt, als Text (führende Nullen bleiben)."""
        self.fields.append(Field("pin", name, label, length=length, skip_if=skip_if))
        return self

    def add_option(self, name, options, default=None, label=None, skip_if=None):
        """Auswahlfeld (eine Option aus einer Liste)."""
        self.fields.append(Field("option", name, label, options=list(options),
                                 default=default, skip_if=skip_if))
        return self

    def add_yes_no(self, name, default=True, label=None, yes="JA", no="NEIN", skip_if=None):
        """Ja/Nein-Feld. Ergebnis True/False."""
        self.fields.append(Field("yesno", name, label, default=default,
                                 yes=yes, no=no, skip_if=skip_if))
        return self

    # ------------------------------------------------ Ablauf
    def _has_prev(self, i):
        """Gibt es vor Schritt i einen Schritt, der gezeigt wird?"""
        for j in range(i):
            f = self.fields[j]
            if f.skip_if is None or not f.skip_if(self.values):
                return True
        return False

    def _screen(self, f, back=True):
        cur = self.values.get(f.name, f.default)
        o = f.opts
        if f.kind == "text":
            return Keyboard(f.label, cur or "", max_length=o["max_length"],
                            min_length=o["min_length"], allow_empty=not f.required,
                            password=o["password"], space=o["space"], back=back)
        if f.kind == "number":
            return NumberKeyboard(f.label, cur, min_value=o["min_value"],
                                  max_value=o["max_value"], max_length=o["max_length"],
                                  allow_empty=not f.required, decimal=o["decimal"],
                                  back=back)
        if f.kind == "pin":
            return NumberKeyboard(f.label, cur, max_length=o["length"],
                                  min_length=o["length"], as_string=True, password=True,
                                  back=back)
        if f.kind == "option":
            opts = o["options"]
            idx = opts.index(cur) if cur in opts else 0
            return OptionStep(f.label, opts, idx, back=back)
        if f.kind == "yesno":
            idx = 0 if (cur is None or cur) else 1
            step = OptionStep(f.label, [True, False], idx, [o["yes"], o["no"]], back=back)
            return step
        raise ValueError(f.kind)

    def run(self):
        """Formular ausführen. Gibt ein Dictionary mit allen Werten zurück.
        Der erste Schritt hat kein <--, darum gibt es keinen Abbruch."""
        nav = state.require_nav()
        self.cancelled = False
        i = 0
        direction = 1
        n = len(self.fields)
        while True:
            if i < 0:
                self.cancelled = True
                self._finish(nav)
                return None
            if i >= n:
                if self.confirm and not self._ask_confirm(nav):
                    i = n - 1
                    direction = -1
                    continue
                self._finish(nav)
                return self.get_values()
            f = self.fields[i]
            if f.skip_if is not None and f.skip_if(self.values):
                self.values.pop(f.name, None)     # kein veralteter Wert
                i += direction
                continue
            res = nav.run(self._screen(f, self._has_prev(i)), clear_after=False)
            if res is None:
                self.cancelled = True
                self._finish(nav)
                return None
            how, value = res
            if how == "next":
                self.values[f.name] = value
                direction = 1
            else:
                self.values.pop(f.name, None)     # zurück: Eingabe zurücksetzen
                direction = -1
            i += direction

    def _finish(self, nav):
        # Nach dem Formular: Display leeren, wenn kein Menü darunter liegt
        if not nav.stack:
            nav.lcd.clear()
        else:
            nav.dirty = True
            nav.draw()

    def _ask_confirm(self, nav):
        from ..ui.widgets import ConfirmScreen
        lines = []
        for f in self.fields:
            if f.name in self.values:
                v = self.values[f.name]
                if f.kind == "pin":
                    v = "*" * len(v or "")
                elif f.kind == "yesno":
                    v = f.opts["yes"] if v else f.opts["no"]
                lines.append("{}: {}".format(f.label, "" if v is None else v))
        return nav.run(ConfirmScreen(self.confirm_text, info=lines), clear_after=False)

    def get_values(self):
        out = {}
        for f in self.fields:
            if f.name in self.values:
                out[f.name] = self.values[f.name]
            elif f.skip_if is None:
                out[f.name] = f.default
        return out

    def set_value(self, name, value):
        self.values[name] = value

    def reset(self):
        """Alle eingegebenen Werte löschen."""
        self.values = {}
        self.cancelled = False
