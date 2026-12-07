# lcdlib/core/config.py
# Zentrale Einstellungen mit Prüfung auf gültige Werte.

from .errors import LCDError

DEFAULTS = {
    "cols": 20,
    "rows": 4,
    "address": 0x27,        # None = automatisch suchen
    "sda": 21,
    "scl": 22,
    "i2c_freq": 100000,
    "i2c_bus": 0,
    "backlight": True,
    "cursor": False,        # Hardwarecursor sichtbar
    "blink": False,         # Hardwarecursor blinkt
    "autoscroll": False,
    "charset": "GERMAN",
    "rom": "A00",
    "overflow": "cut",      # zu langer Text: "cut", "wrap" oder "error"
    "errors": "print",      # Fehlermodus: "print" oder "raise"
    "check_address": True,  # bei init() prüfen, ob das LCD antwortet
    "pin_map": None,        # PCF8574-Belegung: None/"STANDARD", "ALT" oder dict
    "backlight_active_low": False,  # Adapter, bei denen LOW = Licht an
    "i2c_retries": 2,       # Wiederholungen bei kurzen I²C-Störungen
}

SIZES = ((16, 2), (20, 4), (16, 4), (20, 2), (8, 2), (16, 1), (40, 2))


class Config:
    def __init__(self, **kw):
        self.values = dict(DEFAULTS)
        self.update(**kw)

    def update(self, **kw):
        for k in kw:
            if k not in DEFAULTS:
                raise LCDError("Unbekannte Einstellung '{}'.\nErlaubt: {}".format(
                    k, ", ".join(sorted(DEFAULTS.keys()))))
        v = dict(self.values)
        v.update(kw)
        if (v["cols"], v["rows"]) not in SIZES:
            raise LCDError("Ungültige Displaygröße {}x{}.\nUnterstützt: 16x2 und 20x4 "
                           "(außerdem 16x4, 20x2, 8x2, 16x1, 40x2).".format(v["cols"], v["rows"]))
        if v["overflow"] not in ("cut", "wrap", "error"):
            raise LCDError('overflow muss "cut", "wrap" oder "error" sein.')
        a = v["address"]
        if a is not None and not (isinstance(a, int) and 0x03 <= a <= 0x77):
            raise LCDError("Ungültige I2C-Adresse {}.\nMeist 0x27 oder 0x3F – lcdlib.scan_i2c() zeigt sie.".format(a))
        self.values = v
        for k in v:
            setattr(self, k, v[k])

    def as_dict(self):
        return dict(self.values)
