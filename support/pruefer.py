#!/usr/bin/env python3
# support/pruefer.py
# Code-Prüfer und Befehls-Wissen für den KI-Support.
#
# 1. Befehls-Wissen: Alle Befehle der ganzen Bibliothek (lcdlib, Menüs,
#    Tastaturen, sound, rtc, sd, transfer …) werden direkt aus dem Quellcode
#    gelesen – mit genauen Parametern. Es kann also nie veralten.
# 2. Code-Prüfer: Eingefügter Code wird wie von einem Compiler untersucht,
#    ohne ihn auszuführen: falsche/fehlende Parameter, Tippfehler bei Befehlen
#    und Variablen, Menü-Kreise (Hauptmenü() aus einem Untermenü), fehlendes
#    global, .value ohne (), doppelt benutzte Pins …
#
# Auch allein benutzbar:
#     python support/pruefer.py mein_programm.py
#     python support/pruefer.py --befehl message

import ast
import builtins
import os
import re
import sys
import warnings

# Eingefügter Code wird nur untersucht, nie ausgeführt. Python-Warnungen wie
# „invalid escape sequence“ beim Einlesen würden sonst das Server-Fenster füllen
# (der Prüfer meldet solche Stellen selbst verständlich).
warnings.filterwarnings("ignore", category=SyntaxWarning)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LIB = os.path.join(ROOT, "lcdlib")

# Unterpakete, die man selbst importiert (from lcdlib import sound …)
MODULES = ("sound", "piezo", "rtc", "sd", "transfer", "oled")
# interne Namen, die nicht als Befehl gelten
INTERN = {"state", "hold", "release"}


# ================================================================ Signaturen
class Sig:
    """Parameter einer Funktion."""

    def __init__(self, params=(), vararg=False, kwarg=False, kwonly=()):
        self.params = list(params)      # [(name, default_text oder None)]
        self.vararg = vararg
        self.kwarg = kwarg
        self.kwonly = list(kwonly)      # [(name, default_text oder None)]
        self.extra_kw = None            # erlaubte **-Namen (None = alle)

    def names(self):
        return [p for p, _ in self.params] + [p for p, _ in self.kwonly]

    def short(self):
        """Für Meldungen: höchstens 5 Parameter, Rest als „…“."""
        t = self.text()
        parts = t.split(", ")
        return t if len(parts) <= 5 else ", ".join(parts[:5]) + ", …"

    def text(self):
        out = []
        for name, d in self.params:
            out.append(name if d is None else "{}={}".format(name, d))
        if self.vararg:
            out.append("*werte")
        for name, d in self.kwonly:
            out.append(name if d is None else "{}={}".format(name, d))
        if self.kwarg:
            out.append("**einstellungen")
        return ", ".join(out)


_SRC = {}          # id(Baum) -> Quelltext (für 0x27 statt 39)


def _unparse(node, src=None):
    if src is not None:
        seg = ast.get_source_segment(src, node)
        if seg:
            return seg
    try:
        return ast.unparse(node)
    except Exception:          # pragma: no cover – sehr altes Python
        return "…"


def _sig(fn, skip_self=False, src=None):
    a = fn.args
    pos = list(getattr(a, "posonlyargs", [])) + list(a.args)
    defaults = [None] * (len(pos) - len(a.defaults)) + [_unparse(d, src) for d in a.defaults]
    params = [(p.arg, d) for p, d in zip(pos, defaults)]
    if skip_self and params:
        params = params[1:]
    kwonly = [(p.arg, None if d is None else _unparse(d, src))
              for p, d in zip(a.kwonlyargs, a.kw_defaults)]
    return Sig(params, a.vararg is not None, a.kwarg is not None, kwonly)


def _doc(node):
    d = ast.get_docstring(node) or ""
    return " ".join(d.strip().split("\n\n")[0].split())


_ABK = ("z. B.", "z.B.", "d. h.", "u. a.", "bzw.", "ca.", "evtl.", "Nr.")


def first_sentence(text):
    """Erster Satz – Abkürzungen wie „z. B.“ beenden keinen Satz."""
    for i, a in enumerate(_ABK):
        text = text.replace(a, "\x00{}\x00".format(i))
    out = re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ„(])", text.strip())[0]
    for i, a in enumerate(_ABK):
        out = out.replace("\x00{}\x00".format(i), a)
    return out.rstrip(".")


# ================================================================ Bibliothek lesen
class Entry:
    """Ein Befehl: kind = func | class | inst | module | const | prop."""

    def __init__(self, name, kind, sig=None, doc="", members=None, complete=True):
        self.name = name                # z. B. "lcdlib.message", "Menu.add"
        self.kind = kind
        self.sig = sig
        self.doc = doc
        self.members = members if members is not None else {}
        self.complete = complete        # alle Mitglieder bekannt?
        self.section = ""

    def call_text(self):
        if self.kind in ("func", "class", "inst") and self.sig is not None:
            return "{}({})".format(self.name, self.sig.text())
        return self.name


class Library:
    def __init__(self, root=LIB):
        self.root = root
        self._trees = {}
        self._srcs = {}
        self._apis = {}
        self.config_keys = self._config_keys()
        self.lcdlib = self._module("__init__.py", "lcdlib")
        for m in MODULES:
            path = self._find_module(os.path.join(self.root, m))
            if path:
                self.lcdlib.members[m] = self._module(os.path.relpath(path, self.root),
                                                      "lcdlib." + m, kind="module")
        self._descriptions()
        self._extra_kw()

    # -------------------------------------------------- Dateien
    def _tree(self, rel):
        if rel not in self._trees:
            with open(os.path.join(self.root, rel), encoding="utf-8") as f:
                src = f.read()
            self._trees[rel] = (ast.parse(src), rel)
            self._srcs[rel] = src
        return self._trees[rel][0]

    def _find_module(self, base):
        if os.path.isfile(base + ".py"):
            return base + ".py"
        if os.path.isfile(os.path.join(base, "__init__.py")):
            return os.path.join(base, "__init__.py")
        return None

    def _resolve(self, rel, level, module):
        """Datei zu einem relativen Import (from .x.y import …)."""
        base = os.path.dirname(os.path.join(self.root, rel))
        for _ in range(level - 1):
            base = os.path.dirname(base)
        if module:
            base = os.path.join(base, *module.split("."))
        return base

    def _config_keys(self):
        try:
            tree = self._tree(os.path.join("core", "config.py"))
        except OSError:
            return []
        for node in tree.body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "DEFAULTS":
                return [k.value for k in node.value.keys if isinstance(k, ast.Constant)]
        return []

    # -------------------------------------------------- Klassen
    def _class_entry(self, cls, rel, name, depth=0):
        tree = self._tree(rel)
        members, sig, call = {}, None, None
        complete = True
        # Basisklassen zuerst (Methoden erben)
        for b in cls.bases:
            bname = getattr(b, "id", None)
            base = self._find_class(rel, bname) if bname else None
            if base is not None and depth < 4:
                be = self._class_entry(base[0], base[1], name, depth + 1)
                members.update(be.members)
                sig = be.sig
                complete = complete and be.complete
            elif bname not in (None, "object"):
                complete = False
        for node in cls.body:
            if isinstance(node, ast.FunctionDef):
                if node.name == "__init__":
                    sig = _sig(node, True, self._srcs.get(rel))
                elif node.name == "__call__":
                    call = _sig(node, True, self._srcs.get(rel))
                elif node.name == "__getattr__":
                    complete = False
                elif not node.name.startswith("_"):
                    is_prop = any(getattr(d, "id", "") == "property" for d in node.decorator_list)
                    e = Entry(name.split(".")[-1] + "." + node.name,
                              "prop" if is_prop else "func",
                              None if is_prop else _sig(node, True, self._srcs.get(rel)),
                              _doc(node))
                    members[node.name] = e
            elif isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name) and not t.id.startswith("_"):
                        members[t.id] = Entry(name.split(".")[-1] + "." + t.id, "const")
        e = Entry(name, "class", sig or Sig(), _doc(cls), members, complete)
        e.call_sig = call
        del tree
        return e

    def _find_class(self, rel, cname):
        tree = self._tree(rel)
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == cname:
                return node, rel
        # importiert?
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.level:
                for a in node.names:
                    if (a.asname or a.name) == cname:
                        path = self._find_module(self._resolve(rel, node.level, node.module))
                        if path:
                            return self._find_class(os.path.relpath(path, self.root), a.name)
        return None

    # -------------------------------------------------- Module
    def _module(self, rel, name, kind="module"):
        key = rel
        if key in self._apis:
            return self._apis[key]
        tree = self._tree(rel)
        entry = Entry(name, kind)
        self._apis[key] = entry
        members = entry.members
        # Abschnitte (# ==== Tasten) für die Doku
        sections = []
        try:
            with open(os.path.join(self.root, rel), encoding="utf-8") as f:
                for i, line in enumerate(f, 1):
                    m = re.match(r"#\s*[=-]{5,}\s*(.+)", line)
                    if m:
                        sections.append((i, m.group(1).strip()))
        except OSError:
            pass

        def section_of(lineno):
            s = ""
            for ln, title in sections:
                if ln <= lineno:
                    s = title
            return s

        aliases = []
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
                e = self._factory(node, rel, name) or Entry(
                    name + "." + node.name, "func", _sig(node, False, self._srcs.get(rel)),
                    _doc(node))
                if not e.doc:
                    e.doc = _doc(node)
                e.section = section_of(node.lineno)
                members[node.name] = e
            elif isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                e = self._class_entry(node, rel, name + "." + node.name)
                e.section = section_of(node.lineno)
                members[node.name] = e
            elif isinstance(node, ast.Assign) and len(node.targets) == 1 \
                    and isinstance(node.targets[0], ast.Name):
                t = node.targets[0].id
                if t.startswith("_"):
                    continue
                v = node.value
                if isinstance(v, ast.Name):
                    aliases.append((t, v.id, node.lineno))
                elif isinstance(v, ast.Call) and isinstance(v.func, ast.Name):
                    found = self._find_class(rel, v.func.id)
                    if found:
                        ce = self._class_entry(found[0], found[1], name + "." + t)
                        inst = Entry(name + "." + t, "inst", ce.call_sig, ce.doc,
                                     ce.members, ce.complete)
                        inst.section = section_of(node.lineno)
                        members[t] = inst
                elif isinstance(v, ast.Constant) and t.isupper():
                    members[t] = Entry(name + "." + t, "const", doc=repr(v.value))
            elif isinstance(node, ast.ImportFrom) and node.level:
                for a in node.names:
                    public = a.asname or a.name
                    if public.startswith("_") or public in INTERN:
                        continue
                    base = self._resolve(rel, node.level, node.module)
                    sub = self._find_module(os.path.join(base, a.name))
                    if sub:          # ganzes Modul (from . import state)
                        continue
                    path = self._find_module(base)
                    if not path:
                        continue
                    other = self._module(os.path.relpath(path, self.root), "_tmp_" + public)
                    src = other.members.get(a.name)
                    if src is not None:
                        e = _copy(src, name + "." + public)
                        e.section = section_of(node.lineno)
                        members[public] = e
        for t, src, lineno in aliases:
            if src in members:
                e = _copy(members[src], name + "." + t)
                e.doc = e.doc or "Andere Schreibweise für {}.".format(src)
                members[t] = e
        return entry

    def _factory(self, fn, rel, name):
        """def Menu(title="", *a, **kw): from .menus.menu import Menu as _M; return _M(...)
        -> Eintrag der Klasse Menu (Parameter von __init__)."""
        imports = {}
        for node in ast.walk(fn):
            if isinstance(node, ast.ImportFrom) and node.level:
                for a in node.names:
                    imports[a.asname or a.name] = (node.level, node.module, a.name)
        for node in fn.body:
            if isinstance(node, ast.Return) and isinstance(node.value, ast.Call) \
                    and isinstance(node.value.func, ast.Name) \
                    and node.value.func.id in imports:
                level, module, cname = imports[node.value.func.id]
                path = self._find_module(self._resolve(rel, level, module))
                if not path:
                    return None
                found = self._find_class(os.path.relpath(path, self.root), cname)
                if found:
                    e = self._class_entry(found[0], found[1], name + "." + fn.name)
                    e.doc = _doc(fn) or e.doc
                    return e
                # Fabrik ruft eine Funktion im anderen Modul auf
                tree = self._tree(os.path.relpath(path, self.root))
                for f in tree.body:
                    if isinstance(f, ast.FunctionDef) and f.name == cname:
                        return Entry(name + "." + fn.name, "func",
                                     _sig(fn, False, self._srcs.get(rel)), _doc(fn) or _doc(f))
        return None

    # -------------------------------------------------- Beschreibungen
    def _descriptions(self):
        """Fehlende Beschreibungen aus docs/BEFEHLE.md (Tabellen) ergänzen."""
        path = os.path.join(os.path.dirname(self.root), "docs", "BEFEHLE.md")
        table = {}
        try:
            text = open(path, encoding="utf-8").read()
        except OSError:
            return
        for line in text.splitlines():
            m = re.match(r"^\|([^|]*`[^|]*)\|\s*(.+?)\s*\|\s*$", line)
            if not m:
                continue
            code, desc = " ".join(re.findall(r"`([^`]+)`", m.group(1))), m.group(2)
            desc = re.sub(r"\*\*|`", "", desc)
            for call in re.findall(r"([A-Za-z_][\w.]*)\s*\(", code):
                parts = call.split(".")
                if len(parts) == 1 or parts[0] == "lcdlib":
                    table.setdefault(parts[-1], desc)
                table.setdefault(".".join(parts[-2:]).lower(), desc)
        for e in self.all_entries():
            if e.doc:
                continue
            parts = e.name.split(".")
            two = ".".join(parts[-2:]).lower()
            method = parts[0] != "lcdlib"          # Menu.clear ≠ lcdlib.clear
            e.doc = table.get(two) or ("" if method else table.get(parts[-1], ""))

    def _extra_kw(self):
        back = ["Zurück", "ZURÜCK", "zurück", "back"]
        for e in self.all_entries():
            short = e.name.split(".")[-1]
            if e.sig is None or not e.sig.kwarg:
                continue
            if e.name in ("lcdlib.init", "lcdlib.add_lcd", "lcdlib.config"):
                e.sig.extra_kw = list(self.config_keys)
            elif short == "Menu":
                e.sig.extra_kw = back

    # -------------------------------------------------- Abfragen
    def all_entries(self):
        seen = set()
        out = []

        def walk(e):
            for m in e.members.values():
                if id(m) in seen:
                    continue
                seen.add(id(m))
                out.append(m)
                if m.kind in ("module", "class", "inst"):
                    walk(m)
        walk(self.lcdlib)
        return out

    def classes(self):
        return {e.name.split(".")[-1]: e for e in self.all_entries() if e.kind == "class"}

    def lookup(self, text):
        """„message“, „lcdlib.message“, „sound.play“, „menu.add“ -> Entry oder None."""
        parts = [p for p in text.strip().strip("()").split(".") if p]
        if not parts:
            return None
        if parts[0] == "lcdlib":
            parts = parts[1:]
        cur = self.lcdlib
        if len(parts) == 2 and parts[0] not in cur.members:
            # menu.add, kb.run … -> Methode einer Klasse
            for cname, ce in self.classes().items():
                if cname.lower() in parts[0].lower() and parts[1] in ce.members:
                    return ce.members[parts[1]]
        for p in parts:
            if p not in cur.members:
                return None
            cur = cur.members[p]
        return cur if cur is not self.lcdlib else None

    def similar(self, name, candidates):
        return _similar(name, candidates)


def _copy(src, name):
    e = Entry(name, src.kind, src.sig, src.doc, src.members, src.complete)
    e.section = src.section
    if hasattr(src, "call_sig"):
        e.call_sig = src.call_sig
    return e


# ================================================================ Hilfen
def _load_hilfe():
    import importlib.util
    path = os.path.join(LIB, "hilfe.py")
    spec = importlib.util.spec_from_file_location("lcdlib_hilfe_pruefer", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


try:
    HILFE = _load_hilfe()
except Exception:              # pragma: no cover
    HILFE = None


def _similar(name, candidates):
    cands = sorted(set(candidates))
    sim = HILFE.similar(name, cands) if HILFE is not None else []
    if not sim and len(name) >= 4:          # blink -> cursor_blink
        low = name.lower()
        sim = [c for c in cands if low in c.lower()][:3]
    return sim


_LIB = None


def _emoji_draw():
    """lcdlib.oled.emoji_draw (Emoji-Namen) oder None."""
    try:
        sys.path.insert(0, ROOT)
        from lcdlib.oled import emoji_draw
        return emoji_draw
    except Exception:
        return None
    finally:
        if sys.path and sys.path[0] == ROOT:
            sys.path.pop(0)


def library():
    global _LIB
    if _LIB is None:
        _LIB = Library()
    return _LIB


BUILTINS = set(dir(builtins)) | {
    "const", "micropython", "__name__", "__file__", "__doc__", "globals", "locals",
}


# ================================================================ Code finden
_CODE_HINT = re.compile(r"^\s*(import |from |def |class |if |for |while |elif |else|try|except|"
                        r"return\b|[A-Za-z_][\w.]*\s*(\(|=[^=]|\+=|-=)|#|@)")


def extract_code(text):
    """Python-Code aus einer Frage herausholen. Gibt (code, erste_zeile) oder
    (None, 0). erste_zeile = Zeilennummer (1-basiert) in der Frage."""
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    if blocks:
        code = max(blocks, key=len)
        start = text[:text.find(code)].count("\n") + 1
        return code, start
    lines = text.splitlines()
    if len(lines) < 2:
        return None, 0
    codeish = [i for i, l in enumerate(lines) if _CODE_HINT.match(l)]
    if len(codeish) < 2:
        return None, 0
    first, last = codeish[0], codeish[-1]
    # Zeilen nach dem Code (Frage hinten dran) und davor (Frage vorne) abtasten
    best = None
    for i in range(first, min(first + 6, last + 1)):
        for j in range(len(lines), max(last, i + 1) - 1, -1):
            chunk = "\n".join(lines[i:j])
            try:
                ast.parse(chunk)
            except (SyntaxError, ValueError):
                continue
            if best is None or j - i > best[1] - best[0]:
                best = (i, j)
            break
        if best and best[1] - best[0] >= last - first + 1:
            break
    if best:
        return "\n".join(lines[best[0]:best[1]]), best[0] + 1
    # parst nicht: trotzdem zurückgeben (für den Syntaxfehler)
    return "\n".join(lines[first:last + 1]), first + 1


def looks_like_code(code):
    return bool(code) and bool(re.search(r"\b(def|import|lcdlib|Pin|while|for|if)\b", code))


# ================================================================ Prüfung
class Befund(dict):
    def __init__(self, art, zeile, text, code="", funktion=""):
        dict.__init__(self, art=art, zeile=zeile, text=text, code=code, funktion=funktion)


class Checker:
    def __init__(self, code, lib=None):
        self.code = code
        self.lines = code.splitlines()
        self.lib = lib or library()
        self.out = []
        self._seen = set()

    # -------------------------------------------------- Ausgabe
    def add(self, art, node, text, funktion=""):
        line = getattr(node, "lineno", None) if node is not None else None
        key = (art, line, text)
        if key in self._seen:
            return None
        self._seen.add(key)
        code = self.lines[line - 1].strip() if line and line <= len(self.lines) else ""
        b = Befund(art, line, text, code, funktion)
        self.out.append(b)
        return b

    def _src(self, node):
        return ast.get_source_segment(self.code, node) or _unparse(node)

    # -------------------------------------------------- Ablauf
    def run(self):
        try:
            tree = ast.parse(self.code)
        except SyntaxError as e:
            self._syntax(e)
            return self.result()
        try:
            compile(tree, "<code>", "exec")
        except SyntaxError as e:
            self._syntax(e)
        self.tree = tree
        self._collect()
        self._check_lib_calls()
        self._check_user_calls()
        self._check_menu_targets()
        self._check_cycles()
        self._check_scopes()
        self._check_pins()
        self._check_value_attr()
        self._check_menu_value()
        self._check_menu_exit()
        self._check_format()
        self._check_oled()
        self._tips()
        return self.result()

    def result(self):
        order = {"fehler": 0, "warnung": 1, "hinweis": 2, "tipp": 3}
        return sorted(self.out, key=lambda b: (order[b["art"]], b["zeile"] or 0))

    # -------------------------------------------------- Syntax
    def _syntax(self, e):
        msg = e.msg or "invalid syntax"
        kind = type(e).__name__
        text = "{}: {}".format(kind, msg)
        if HILFE is not None:
            lines = HILFE.explain_text(kind, msg)
            fix = [l.strip() for l in lines if l.strip()[:2] in ("1.", "→ ")]
            mean = [l[10:] for l in lines if l.startswith("Bedeutet: ")]
            if mean:
                text += " – " + mean[0]
            if fix:
                text += " Lösung: " + fix[0].lstrip("1. ").lstrip("→ ")
        node = type("N", (), {"lineno": e.lineno})()
        self.add("fehler", node, text)

    # -------------------------------------------------- Sammeln
    def _collect(self):
        t = self.tree
        self.imports = {}           # Name -> Entry (lcdlib, sound, message …)
        self.star = False
        self.funcs = {}             # Name -> FunctionDef (oberste Ebene)
        self.module_names = set()   # alles, was es auf Modulebene gibt
        self.pins = {}              # Variable -> Pin-Nummer
        self.consts = {}            # Variable -> Zahl (T=4)
        lib = self.lib.lcdlib
        # Ausschnitt ohne import-Zeilen: Rest des Programms fehlt – dann
        # nicht über unbekannte Namen meckern, lcdlib als importiert annehmen
        self.fragment = not any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(t))
        if self.fragment:
            self.imports["lcdlib"] = lib
            for m in MODULES:
                self.imports[m] = lib.members[m]
        for node in ast.walk(t):
            if isinstance(node, ast.Import):
                for a in node.names:
                    name = a.asname or a.name.split(".")[0]
                    self.module_names.add(name)
                    if a.name == "lcdlib":
                        self.imports[name] = lib
                    elif a.name.startswith("lcdlib."):
                        sub = lib.members.get(a.name.split(".")[1])
                        if a.asname and sub is not None:
                            self.imports[a.asname] = sub
                        elif not a.asname:
                            self.imports["lcdlib"] = lib
            elif isinstance(node, ast.ImportFrom):
                for a in node.names:
                    if a.name == "*":
                        self.star = True
                        continue
                    name = a.asname or a.name
                    self.module_names.add(name)
                    if node.module == "lcdlib":
                        if a.name in lib.members:
                            self.imports[name] = lib.members[a.name]
                        else:
                            self.add("fehler", node, "„{}“ gibt es in lcdlib nicht.{}".format(
                                a.name, self._meintest(a.name, lib.members)))
                    elif node.module and node.module.startswith("lcdlib."):
                        sub = lib.members.get(node.module.split(".")[1])
                        if sub is not None and a.name in sub.members:
                            self.imports[name] = sub.members[a.name]
        for node in t.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.funcs[node.name] = node
            if isinstance(node, ast.ClassDef):
                self.module_names.add(node.name)
        for node in ast.walk(t):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                self.module_names.add(node.name)
        # Namen, die auf Modulebene (oder per global) gesetzt werden
        for node in t.body:
            for n in ast.walk(node) if not isinstance(node, (ast.FunctionDef, ast.ClassDef)) else []:
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                    self.module_names.add(n.id)
                if isinstance(n, ast.ExceptHandler) and n.name:
                    self.module_names.add(n.name)
        for f in self.funcs.values():
            g = self._globals(f)
            for n in ast.walk(f):
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and n.id in g:
                    self.module_names.add(n.id)
        # Pins und Zahlen
        for node in t.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                    and isinstance(node.targets[0], ast.Name):
                var = node.targets[0].id
                v = node.value
                if isinstance(v, ast.Constant) and isinstance(v.value, int):
                    self.consts[var] = v.value
                if isinstance(v, ast.Call) and self._is_pin(v.func) and v.args:
                    n = self._int(v.args[0])
                    if n is not None:
                        self.pins[var] = (n, node, self._pin_out(v))

    def _globals(self, f):
        g = set()
        for n in ast.walk(f):
            if isinstance(n, ast.Global):
                g.update(n.names)
        return g

    def _is_pin(self, func):
        return (isinstance(func, ast.Name) and func.id == "Pin") or \
               (isinstance(func, ast.Attribute) and func.attr == "Pin")

    def _pin_out(self, call):
        for a in list(call.args[1:]) + [k.value for k in call.keywords]:
            if isinstance(a, ast.Attribute) and a.attr == "OUT":
                return True
        return False

    def _int(self, node):
        if isinstance(node, ast.Constant) and isinstance(node.value, int) \
                and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.Name) and node.id in self.consts:
            return self.consts[node.id]
        return None

    @staticmethod
    def _vorschlaege(name, candidates):
        cands = sorted(set(candidates))
        sim = _similar(name, cands)
        if not sim and len(name) >= 2:
            sim = [c for c in cands if c.lower().startswith(name.lower())][:3]
        return sim

    def _meintest(self, name, candidates):
        sim = self._vorschlaege(name, candidates)
        return " Meintest du: {} ?".format(", ".join(sim)) if sim else ""

    # -------------------------------------------------- Typen von Variablen
    def _scope_types(self, scope):
        """Variable -> Klasse (Entry), z. B. menu = lcdlib.Menu(...)."""
        types = {}
        for n in ast.walk(scope):
            if isinstance(n, ast.Assign) and len(n.targets) == 1 \
                    and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Call):
                e = self.resolve(n.value.func, {})
                if e is not None and e.kind == "class":
                    types[n.targets[0].id] = e
        return types

    def resolve(self, node, types):
        if isinstance(node, ast.Name):
            if node.id in types:
                return ("inst", types[node.id])
            return self.imports.get(node.id)
        if isinstance(node, ast.Attribute):
            base = self.resolve(node.value, types)
            if base is None:
                return None
            if isinstance(base, tuple):             # Objekt einer Klasse
                return base[1].members.get(node.attr)
            if base.kind in ("module", "inst") and node.attr in base.members:
                return base.members[node.attr]
            if base.kind == "class":
                return None
            return None
        return None

    # -------------------------------------------------- lcdlib-Aufrufe
    def _scopes(self):
        yield self.tree, ""
        for name, f in self.funcs.items():
            yield f, name

    def _walk(self, scope):
        """Alle Knoten eines Bereichs; auf Modulebene ohne die Funktionen."""
        if scope is not self.tree:
            for n in ast.walk(scope):
                yield n
            return
        for top in scope.body:
            if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            for n in ast.walk(top):
                yield n

    def _check_lib_calls(self):
        module_types = self._scope_types(self.tree) if not self.funcs else {}
        for scope, fname in self._scopes():
            types = dict(module_types)
            types.update(self._scope_types(scope))
            nodes = scope.body if scope is self.tree else [scope]
            for top in nodes:
                if scope is self.tree and isinstance(top, (ast.FunctionDef, ast.ClassDef)):
                    continue
                for n in ast.walk(top):
                    if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Load):
                        self._check_attr(n, types, fname)
                    if isinstance(n, ast.Call):
                        e = self.resolve(n.func, types)
                        if isinstance(e, Entry):
                            self._check_args(n, e, fname)

    def _check_attr(self, n, types, fname):
        base = self.resolve(n.value, types)
        if base is None:
            return
        if isinstance(base, tuple):
            cls = base[1]
            if cls.complete and n.attr not in cls.members and not n.attr.startswith("_"):
                var = n.value.id if isinstance(n.value, ast.Name) else "…"
                b = self.add("fehler", n, "{}.{} gibt es nicht ({} ist ein {}).{}".format(
                    var, n.attr, var, cls.name, self._meintest(n.attr, cls.members)), fname)
                if b is not None and var != "…":
                    # für die sichere Tippfehler-Anzeige im Support
                    b["falsch"] = var + "." + n.attr
                    b["vorschlaege"] = self._vorschlaege(n.attr, cls.members)
            return
        if base.kind == "module" and n.attr not in base.members and not n.attr.startswith("_"):
            prefix = _unparse(n.value)
            self.add("fehler", n, "{}.{} gibt es nicht.{}".format(
                prefix, n.attr, self._meintest(n.attr, base.members)), fname)

    def _check_args(self, call, e, fname):
        if e.kind == "class":
            sig, label = e.sig, e.name
        elif e.kind in ("func", "inst"):
            sig, label = e.sig, e.name
        else:
            return
        if sig is None:
            return
        if any(isinstance(a, ast.Starred) for a in call.args) or \
                any(k.arg is None for k in call.keywords):
            return
        label = label.replace("lcdlib.lcdlib", "lcdlib")
        names = sig.names()
        npos = len(call.args)
        if npos > len(sig.params) and not sig.vararg:
            self.add("fehler", call, "{}() nimmt höchstens {} Werte, bekommt {}. Richtig: {}({})".format(
                label, len(sig.params), npos, label, sig.short()), fname)
        given = set(p for p, _ in sig.params[:npos])
        for k in call.keywords:
            if k.arg in names:
                if k.arg in given:
                    self.add("fehler", call, "{}(): {} ist doppelt angegeben (einmal ohne "
                             "und einmal mit Namen).".format(label, k.arg), fname)
                given.add(k.arg)
                continue
            if sig.kwarg and (sig.extra_kw is None or k.arg in sig.extra_kw):
                continue
            allowed = names + (sig.extra_kw or [])
            self.add("fehler", call, "{}(): Den Parameter „{}“ gibt es nicht.{} Richtig: {}({})".format(
                label, k.arg, self._meintest(k.arg, allowed), label, sig.short()), fname)
        missing = [p for p, d in sig.params if d is None and p not in given]
        missing += [p for p, d in sig.kwonly if d is None and p not in given]
        if missing:
            self.add("fehler", call, "{}() braucht noch: {}. Richtig: {}({})".format(
                label, ", ".join(missing), label, sig.short()), fname)

    # -------------------------------------------------- eigene Funktionen
    def _need(self, f):
        a = f.args
        pos = list(getattr(a, "posonlyargs", [])) + list(a.args)
        req = len(pos) - len(a.defaults)
        return req, (None if a.vararg else len(pos)), [p.arg for p in pos], a.kwarg is not None

    def _local_names(self, f):
        names = set()
        for n in ast.walk(f):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                names.add(n.id)
            elif isinstance(n, ast.arg):
                names.add(n.arg)
        return names - self._globals(f)

    def _check_user_calls(self):
        for scope, fname in self._scopes():
            local = self._local_names(scope) if scope is not self.tree else set()
            for n in self._walk(scope):
                if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Name)):
                    continue
                g = n.func.id
                if g not in self.funcs or g in local:
                    continue
                if any(isinstance(a, ast.Starred) for a in n.args) or \
                        any(k.arg is None for k in n.keywords):
                    continue
                req, most, pnames, kw = self._need(self.funcs[g])
                given = len(n.args) + len([k for k in n.keywords if k.arg in pnames])
                if given < req:
                    fehlt = pnames[len(n.args):req]
                    fehlt = [p for p in fehlt if p not in [k.arg for k in n.keywords]]
                    self.add("fehler", n, "{}() braucht {} Wert(e) ({}), bekommt {}. "
                             "Es fehlt: {} – so: {}({}).".format(
                                 g, req, ", ".join(pnames[:req]), given, ", ".join(fehlt),
                                 g, ", ".join(pnames[:req])), fname)
                elif most is not None and len(n.args) > most:
                    self.add("fehler", n, "{}() nimmt {} Wert(e), bekommt {}. Bei def {}(…) "
                             "die Klammern prüfen.".format(g, most, len(n.args), g), fname)
                for k in n.keywords:
                    if k.arg not in pnames and not kw:
                        self.add("fehler", n, "{}() hat keinen Parameter „{}“.{}".format(
                            g, k.arg, self._meintest(k.arg, pnames)), fname)

    # -------------------------------------------------- Menüs
    def _menu_adds(self, scope, nodes=None):
        """Aufrufe wie menu.add("Text", Funktion) – (Call, Ziel-Ausdruck)."""
        for n in (nodes if nodes is not None else ast.walk(scope)):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                    and n.func.attr in ("add", "on_button", "insert"):
                target = n.args[1] if len(n.args) > 1 else None
                for k in n.keywords:
                    if k.arg in ("target", "func"):
                        target = k.value
                if n.func.attr == "on_button" and len(n.args) > 1:
                    target = n.args[1]
                if target is not None:
                    yield n, target

    @staticmethod
    def _returns_function(fdef):
        """True, wenn die Funktion eine Funktion zurückgibt (Funktions-Fabrik,
        z. B. def abspielen(name): def spielen(): …; return spielen).
        Dann ist menu.add(text, abspielen(name)) richtig."""
        inner = {n.name for n in fdef.body if isinstance(n, ast.FunctionDef)}
        for n in ast.walk(fdef):
            if isinstance(n, ast.Return) and n.value is not None:
                if isinstance(n.value, ast.Lambda):
                    return True
                if isinstance(n.value, ast.Name) and n.value.id in inner:
                    return True
        return False

    def _check_menu_targets(self):
        for scope, fname in self._scopes():
            for call, target in self._menu_adds(scope, self._walk(scope)):
                if isinstance(target, ast.Call) and isinstance(target.func, ast.Name) \
                        and target.func.id in self.funcs \
                        and not self._returns_function(self.funcs[target.func.id]):
                    g = target.func.id
                    self.add("fehler", call, "Bei {}(…, {}()) die Klammern weglassen: {}. "
                             "Mit () wird {} sofort beim Bauen des Menüs ausgeführt statt beim "
                             "Auswählen.".format(call.func.attr, g, self._src(call).replace(
                                 g + "()", g), g), fname)
                elif isinstance(target, ast.Name) and target.id in self.funcs:
                    req = self._need(self.funcs[target.id])[0]
                    if req:
                        self.add("fehler", call, "{} braucht {} Wert(e), aber ein Menü ruft "
                                 "Funktionen ohne Werte auf → TypeError beim Auswählen. "
                                 "def {}(): mit leeren Klammern schreiben (Werte über "
                                 "Variablen).".format(target.id, req, target.id), fname)
        for n in ast.walk(self.tree):        # lcdlib.run(An(), …)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                    and n.func.attr == "run" and n.args \
                    and isinstance(n.args[0], ast.Call) \
                    and isinstance(n.args[0].func, ast.Name) and n.args[0].func.id in self.funcs:
                g = n.args[0].func.id
                self.add("fehler", n, "lcdlib.run({}()) – Klammern weglassen: "
                         "lcdlib.run({}, globals())".format(g, g))

    def _builds_menu(self, f):
        for n in ast.walk(f):
            if isinstance(n, ast.Call):
                e = self.resolve(n.func, {})
                if isinstance(e, Entry) and e.name.split(".")[-1] in (
                        "Menu", "Keyboard", "NumberKeyboard", "Form", "Page"):
                    return True
        return False

    def _edges(self):
        edges = {f: set() for f in self.funcs}
        for name, f in self.funcs.items():
            for n in ast.walk(f):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                        and n.func.id in self.funcs:
                    edges[name].add(n.func.id)
            for _, target in self._menu_adds(f):
                if isinstance(target, ast.Name) and target.id in self.funcs:
                    edges[name].add(target.id)
        return edges

    def _check_cycles(self):
        edges = self._edges()
        found = []
        for start in self.funcs:
            # kürzester Weg von start zurück zu start
            prev = {start: None}
            queue = [start]
            hit = None
            while queue and hit is None:
                cur = queue.pop(0)
                for nxt in sorted(edges[cur]):
                    if nxt == start:
                        hit = cur
                        break
                    if nxt not in prev:
                        prev[nxt] = cur
                        queue.append(nxt)
            if hit is None:
                continue
            path = [hit]
            while prev[path[-1]] is not None:
                path.append(prev[path[-1]])
            path = list(reversed(path))
            if set(path) in [set(p) for p in found]:
                continue
            found.append(path)
        depth = self._depths(edges)
        for path in found[:4]:
            # so drehen, dass der Kreis bei der „obersten“ Funktion (z. B. Hauptmenü)
            # beginnt: dann ist last -> first der Aufruf, der zurückspringt
            i = min(range(len(path)), key=lambda k: (depth.get(path[k], 99), k))
            path = path[i:] + path[:i]
            kreis = " → ".join(path + [path[0]])
            last, first = path[-1], path[0]
            call = self._call_node(self.funcs[last], first)
            menu = any(self._builds_menu(self.funcs[p]) for p in path)
            if len(path) == 1:
                text = ("{} ruft sich selbst auf (bzw. öffnet sich selbst als Menüpunkt). "
                        "Jedes Mal kommt eine neue Ebene dazu – nach einiger Zeit „maximum "
                        "recursion depth exceeded“. Wiederholen mit einer while-Schleife "
                        "(continue), zurück mit return.".format(first))
            else:
                text = ("Kreis: {}. In {} steht {} – dadurch wird {} noch einmal zusätzlich "
                        "geöffnet statt zurückzugehen.{} Zurück mit return (das vorige Menü "
                        "ist noch offen), Wiederholen mit while.".format(
                            kreis, last, first + "()" if isinstance(call, ast.Call)
                            and isinstance(call.func, ast.Name) else self._src(call)
                            if isinstance(call, ast.Call) else first, first,
                            " Menüs liegen dann doppelt übereinander und springen "
                            "durcheinander." if menu else ""))
            self.add("warnung", call, text, last)

    def _depths(self, edges):
        """Abstand jeder Funktion vom Programmstart (unten aufgerufen = 0)."""
        roots = set()
        for node in self.tree.body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                continue
            for n in ast.walk(node):
                if isinstance(n, ast.Name) and n.id in self.funcs:
                    roots.add(n.id)
        called = {g for v in edges.values() for g in v}
        roots |= {f for f in self.funcs if f not in called}
        depth = {r: 0 for r in roots}
        queue = list(roots)
        while queue:
            cur = queue.pop(0)
            for nxt in edges.get(cur, ()):
                if nxt not in depth:
                    depth[nxt] = depth[cur] + 1
                    queue.append(nxt)
        return depth

    def _call_node(self, f, target):
        for n in ast.walk(f):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == target:
                return n
        for call, t in self._menu_adds(f):
            if isinstance(t, ast.Name) and t.id == target:
                return call
        return f

    # -------------------------------------------------- Variablen
    def _check_scopes(self):
        if self.star:
            return
        if self.fragment:
            # nur sichere Fälle: Variable in einer Funktion gelesen, bevor sie
            # dort gesetzt wird (UnboundLocalError) – egal was sonst noch existiert
            for name, f in self.funcs.items():
                g = self._globals(f)
                self._unbound(f, name, g, self._local_names(f), None)
            return
        module_defined = self.module_names | set(self.funcs) | set(self.imports)
        for scope, fname in self._scopes():
            if scope is self.tree:
                self._names_in(scope, module_defined, set(), "")
                continue
            g = self._globals(scope)
            local = self._local_names(scope)
            self._names_in(scope, module_defined, local | g, fname)
            self._unbound(scope, fname, g, local, module_defined)
            self._global_typos(scope, fname, g, local, module_defined)

    def _names_in(self, scope, module_defined, local, fname):
        known = module_defined | local | BUILTINS
        # Namen aus Lambdas/Comprehensions/inneren Funktionen
        for n in ast.walk(scope):
            if isinstance(n, ast.arg):
                known.add(n.arg)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                known.add(n.id)
            if isinstance(n, ast.ExceptHandler) and n.name:
                known.add(n.name)
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                known.add(n.name)
        body = scope.body if scope is self.tree else [scope]
        for top in body:
            if scope is self.tree and isinstance(top, (ast.FunctionDef, ast.ClassDef)):
                continue
            for n in ast.walk(top):
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in known:
                    tip = ""
                    if HILFE is not None and n.id in HILFE.IMPORTS:
                        tip = " Oben ins Programm: " + HILFE.IMPORTS[n.id]
                    else:
                        tip = self._meintest(n.id, known - BUILTINS)
                    ganz = len(self.lines) >= 12      # ganzes Programm statt Schnipsel
                    self.add("fehler" if ganz else "warnung", n,
                             "„{}“ ist nirgends festgelegt → NameError.{}{}".format(
                                 n.id, tip, "" if ganz else " (Falls es in einem Teil steht, "
                                 "der hier fehlt: ignorieren.)"), fname)

    def _unbound(self, f, fname, g, local, module_defined):
        fragment = module_defined is None
        if fragment:
            module_defined = _Everything()
        stores, loads = {}, {}
        for n in ast.walk(f):
            if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name):
                name = n.target.id
                if name not in g and name in module_defined and name not in self._params(f):
                    loads.setdefault(name, n.lineno - 0.5)
            if isinstance(n, ast.Name):
                if isinstance(n.ctx, ast.Store):
                    stores[n.id] = min(stores.get(n.id, 1e9), n.lineno)
                elif isinstance(n.ctx, ast.Load):
                    loads[n.id] = min(loads.get(n.id, 1e9), n.lineno)
        params = self._params(f)
        for name, sl in stores.items():
            if name in g or name in params or name not in module_defined or name in self.funcs:
                continue
            ll = loads.get(name)
            if ll is not None and ll <= sl:
                node = self._first(f, name)
                self.add("fehler", node, "In {} wird „{}“ verändert, aber global {} fehlt → "
                         "UnboundLocalError. Erste Zeile in {}: global {}".format(
                             fname, name, name, fname, name), fname)
            elif ll is None and not fragment and self._read_elsewhere(name, f):
                node = self._first(f, name)
                self.add("hinweis", node, "{} setzt „{}“ nur für sich selbst (lokal) – die "
                         "Variable außerhalb bleibt gleich. Soll der neue Wert überall gelten: "
                         "global {} als erste Zeile in {}.".format(fname, name, name, fname), fname)

    def _params(self, f):
        a = f.args
        return {p.arg for p in list(getattr(a, "posonlyargs", [])) + a.args + a.kwonlyargs}

    def _first(self, f, name):
        best = None
        for n in ast.walk(f):
            if isinstance(n, ast.Name) and n.id == name:
                if best is None or n.lineno < best.lineno:
                    best = n
        return best or f

    def _read_elsewhere(self, name, f):
        for other in [self.tree] + [x for x in self.funcs.values() if x is not f]:
            body = [other] if other is not self.tree else [
                s for s in self.tree.body if not isinstance(s, (ast.FunctionDef, ast.ClassDef))]
            for top in body:
                for n in ast.walk(top):
                    if isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Load):
                        if other is not self.tree and name in self._local_names(other):
                            continue
                        return True
        return False

    def _global_typos(self, f, fname, g, local, module_defined):
        used = {n.id for n in ast.walk(f) if isinstance(n, ast.Name)}
        for node in ast.walk(f):
            if not isinstance(node, ast.Global):
                continue
            for name in node.names:
                if name in used or name in module_defined:
                    continue
                sim = _similar(name, module_defined)
                if sim:
                    self.add("hinweis", node, "global {} – diese Variable gibt es nirgends. "
                             "Tippfehler? Meintest du: {} ?".format(name, ", ".join(sim)), fname)

    # -------------------------------------------------- Pins
    def _check_pins(self):
        use = {}                    # Pin -> [Beschreibung]

        def note(pin, what, node):
            if pin is None:
                return
            use.setdefault(pin, []).append((what, node))
        for var, (pin, node, out) in self.pins.items():
            note(pin, var, node)
            if out and 34 <= pin <= 39:
                self.add("fehler", node, "GPIO {} kann nur lesen (Eingang), nicht schalten – "
                         "für {} einen anderen Pin nehmen (z. B. 16, 17, 18, 19).".format(pin, var))
            if 6 <= pin <= 11:
                self.add("fehler", node, "GPIO {} gehört zum Flash-Speicher des ESP32 – "
                         "nicht benutzen (ESP32 stürzt ab).".format(pin))
            if pin > 39:
                self.add("fehler", node, "GPIO {} gibt es beim ESP32 nicht (0–39).".format(pin))
        for n in ast.walk(self.tree):
            if not isinstance(n, ast.Call):
                continue
            e = self.resolve(n.func, {})
            if not isinstance(e, Entry):
                continue
            short = e.name.split(".")[-1]
            if short == "buttons":
                for k in n.keywords:
                    note(self._int(k.value), "Taste {}".format(k.arg), n)
            elif e.name in ("lcdlib.init", "lcdlib.add_lcd"):
                for k in n.keywords:
                    if k.arg in ("sda", "scl"):
                        note(self._int(k.value), "LCD {}".format(k.arg.upper()), n)
        for pin, users in sorted(use.items()):
            names = sorted({u for u, _ in users})
            if len(names) > 1:
                self.add("hinweis", users[-1][1], "Pin {} wird mehrfach benutzt: {}. Gewollt? "
                         "(Taste und eigener Pin(…) am selben Kabel gehen, aber jede Taste "
                         "wirkt dann auch im Menü.)".format(pin, " und ".join(names)))

    # -------------------------------------------------- .value ohne ()
    def _check_value_attr(self):
        pins = set(self.pins)
        for scope, fname in self._scopes():
            for n in self._walk(scope):
                tests = []
                if isinstance(n, ast.Compare):
                    tests = [n.left] + list(n.comparators)
                elif isinstance(n, (ast.If, ast.While)):
                    tests = [n.test]
                for t in tests:
                    if isinstance(t, ast.Attribute) and t.attr == "value" \
                            and isinstance(t.value, ast.Name) and t.value.id in pins:
                        self.add("fehler", t, "{}.value ohne Klammern – so wird der Pin nicht "
                                 "gelesen und der Vergleich ist immer falsch. Richtig: "
                                 "{}.value()".format(t.value.id, t.value.id), fname)

    # -------------------------------------------------- menu.run() verworfen
    # -------------------------------------------------- "{name}".format(...)
    def _check_format(self):
        """"{pokal} {} ms".format(zeit) -> KeyError: Namen in { } brauchen name=...
        Bei OLED-Emojis ist die Lösung {{pokal}} (doppelte Klammern)."""
        import string
        em = _emoji_draw()
        emojis = set(em.ORDER) | set(em.ALIASES) if em else set()
        for scope, fname in self._scopes():
            for n in self._walk(scope):
                if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                        and n.func.attr == "format" and isinstance(n.func.value, ast.Constant)
                        and isinstance(n.func.value.value, str)):
                    continue
                if any(k.arg is None for k in n.keywords):
                    continue                            # **werte: nicht prüfbar
                given = {k.arg for k in n.keywords}
                try:
                    fields = [f for _, f, _, _ in string.Formatter().parse(n.func.value.value)
                              if f]
                except ValueError:
                    self.add("fehler", n, "Die Klammern { } im Text passen nicht zusammen → "
                             "ValueError. Eine { allein schreibt man als {{.", fname)
                    continue
                for f in fields:
                    name = re.split(r"[.\[!:]", f, maxsplit=1)[0]
                    if not name or name.isdigit() or name in given:
                        continue
                    if name in emojis or name.replace("ue", "ü") in emojis:
                        self.add("fehler", n, "„{{{0}}}“ in .format(): .format() sucht einen Wert "
                                 "namens {0} → KeyError: '{0}'. Für das OLED-Emoji doppelte "
                                 "Klammern schreiben: {{{{{0}}}}}".format(name), fname)
                    else:
                        self.add("fehler", n, "„{{{0}}}“ in .format(), aber kein {0}=… in den "
                                 "Klammern → KeyError: '{0}'. Entweder .format({0}={0}) "
                                 "oder {{}} ohne Namen.".format(name), fname)

    # -------------------------------------------------- OLED
    # Funktion -> (Position des Texts, Name des Parameters)
    _OLED_TEXT = {"print_line": (1, "text"), "print_at": (2, "text"),
                  "scroll_text": (0, "text"), "lauftext": (0, "text")}
    @staticmethod
    def _arg(call, pos, name):
        if name and any(k.arg == name for k in call.keywords):
            return next(k.value for k in call.keywords if k.arg == name)
        return call.args[pos] if pos is not None and len(call.args) > pos else None

    def _check_oled(self):
        """OLED: unbekannte Emoji-Namen, {name} im Text, display=3,
        LCD-Befehle (Menü, message …) auf dem OLED."""
        em = _emoji_draw()
        if em is None:
            return
        names = list(em.ORDER) + list(em.ALIASES)

        def vorschlag(name):
            s = _similar(em.norm(name), names)
            return " Meintest du: {} ?".format(", ".join(s[:3])) if s else ""

        module_types = self._scope_types(self.tree) if not self.funcs else {}
        for scope, fname in self._scopes():
            types = dict(module_types)
            types.update(self._scope_types(scope))
            for n in self._walk(scope):
                if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Load):
                    base = self.resolve(n.value, types)
                    if isinstance(base, Entry) and base.name == "lcdlib.oled" \
                            and n.attr not in base.members and not n.attr.startswith("_"):
                        if n.attr == "print_center":
                            self.add("hinweis", n, "Auf dem OLED: oled.print_line(zeile, "
                                     "\"Text\", align=\"center\").", fname)
                        elif self.lib.lookup("lcdlib." + n.attr):
                            self.add("hinweis", n, "lcdlib.{}(…) ist ein LCD-Befehl. OLEDs "
                                     "haben keine Menüs, Meldungen oder Tastaturen – die "
                                     "bleiben auf dem LCD. Aufs OLED kommen nur Text "
                                     "(oled.print, oled.print_line), Emojis (oled.emoji) "
                                     "und Lauftext (oled.scroll_text).".format(n.attr), fname)
                    continue
                if not isinstance(n, ast.Call):
                    continue
                e = self.resolve(n.func, types)
                if not (isinstance(e, Entry) and e.name.startswith("lcdlib.oled.")):
                    continue
                fn = e.name.rsplit(".", 1)[1]
                d = self._arg(n, None, "display")
                if isinstance(d, ast.Constant) and d.value is not None \
                        and d.value not in (1, 2):
                    self.add("fehler", n, "display={!r} gibt es nicht: 1 = linkes OLED, "
                             "2 = rechtes OLED, weglassen = beide zusammen.".format(d.value),
                             fname)
                if fn == "emoji":
                    a = self._arg(n, 0, "name")
                    if isinstance(a, ast.Constant) and isinstance(a.value, str) \
                            and not em.exists(a.value):
                        self.add("fehler", n, "Emoji „{}“ gibt es nicht → OLED-FEHLER.{} "
                                 "Alle Namen: oled.emojis()".format(a.value, vorschlag(a.value)),
                                 fname)
                    continue
                if fn == "print":
                    texts = list(n.args)
                elif fn in self._OLED_TEXT:
                    texts = [self._arg(n, *self._OLED_TEXT[fn])]
                else:
                    continue
                for t in texts:
                    parts = [t] if isinstance(t, ast.Constant) else \
                        [v for v in t.values if isinstance(v, ast.Constant)] \
                        if isinstance(t, ast.JoinedStr) else []
                    for p in parts:
                        if not isinstance(p.value, str):
                            continue
                        for tok in re.findall(r"\{([^{}]+)\}", p.value):
                            if not em.exists(tok):
                                self.add("hinweis", n, "„{{{0}}}“ ist kein Emoji-Name – das "
                                         "OLED zeigt den Text {{{0}}} so an.{1}".format(
                                             tok, vorschlag(tok)), fname)

    # -------------------------------------------------- Menü ohne Ausgang
    def _returns_exit(self, f):
        for n in ast.walk(f):
            if isinstance(n, ast.Return) and n.value is not None:
                v = n.value
                if (isinstance(v, ast.Attribute) and v.attr == "EXIT") or \
                        (isinstance(v, ast.Name) and v.id == "EXIT"):
                    return True
        return False

    def _check_menu_exit(self):
        """Menü ohne Zurück, in dem jeder Punkt nur eine Funktion startet:
        Nach der Funktion ist man wieder im selben Menü – man kommt nie heraus
        (außer man öffnet von dort ein neues Menü → Menüs liegen doppelt)."""
        for scope, fname in self._scopes():
            for n in self._walk(scope):
                if not (isinstance(n, ast.Assign) and len(n.targets) == 1
                        and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Call)):
                    continue
                e = self.resolve(n.value.func, {})
                if not (isinstance(e, Entry) and e.name.split(".")[-1] == "Menu"):
                    continue
                kws = {k.arg: k.value for k in n.value.keywords}
                ohne_zurueck = any(isinstance(kws.get(k), ast.Constant) and kws[k].value in (False, None)
                                   for k in ("Zurück", "ZURÜCK", "zurück", "back"))
                ohne_zurueck = ohne_zurueck or (isinstance(kws.get("back_item"), ast.Constant)
                                                and kws["back_item"].value is None)
                if not ohne_zurueck or (isinstance(kws.get("exit_on_left"), ast.Constant)
                                        and kws["exit_on_left"].value):
                    continue
                var = n.targets[0].id
                ausgang, ziele, run = False, [], None
                for m in self._walk(scope):
                    if not (isinstance(m, ast.Call) and isinstance(m.func, ast.Attribute)
                            and isinstance(m.func.value, ast.Name) and m.func.value.id == var):
                        continue
                    attr = m.func.attr
                    if attr == "run":
                        run = m
                    elif attr in ("close", "back"):
                        ausgang = True
                    elif attr in ("add", "insert"):
                        target = m.args[1] if len(m.args) > 1 else None
                        for k in m.keywords:
                            if k.arg == "target":
                                target = k.value
                            if k.arg == "value":
                                ausgang = True
                        if target is None or (isinstance(target, ast.Constant)
                                              and target.value is None):
                            ausgang = True
                        elif isinstance(target, ast.Name) and target.id in self.funcs:
                            ziele.append(target.id)
                            if self._returns_exit(self.funcs[target.id]):
                                ausgang = True
                        else:
                            ausgang = True      # Untermenü o. Ä.: nicht sicher
                    elif attr.startswith("add_"):
                        pass
                if ausgang or not ziele or run is None:
                    continue
                self.add("warnung", run, "Aus dem Menü „{}“ kommt man nicht heraus: Zurück ist aus, "
                         "und jeder Punkt startet nur eine Funktion ({}). Ist die Funktion fertig, "
                         "ist man WIEDER IN DIESEM MENÜ – Code nach {}.run() läuft nie. Lösung: "
                         "menu.add(\"Text\", value=1) und wahl = {}.run(), dann mit if entscheiden "
                         "(oder in der Funktion return lcdlib.EXIT).".format(
                             self._menu_title(n.value), ", ".join(dict.fromkeys(ziele)), var, var), fname)

    def _menu_title(self, call):
        if call.args and isinstance(call.args[0], ast.Constant):
            return str(call.args[0].value)
        return "…"

    def _check_menu_value(self):
        for scope, fname in self._scopes():
            if scope is self.tree and self.funcs:
                continue
            types = self._scope_types(scope)
            menus = {v for v, e in types.items() if e.name.endswith("Menu")}
            with_value = set()
            for n in ast.walk(scope):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                        and n.func.attr == "add" and isinstance(n.func.value, ast.Name) \
                        and n.func.value.id in menus \
                        and any(k.arg == "value" for k in n.keywords) \
                        and len(n.args) < 2:
                    with_value.add(n.func.value.id)
            for n in ast.walk(scope):
                if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) \
                        and isinstance(n.value.func, ast.Attribute) \
                        and n.value.func.attr == "run" \
                        and isinstance(n.value.func.value, ast.Name) \
                        and n.value.func.value.id in with_value:
                    v = n.value.func.value.id
                    self.add("warnung", n, "{}.run() gibt den gewählten value zurück, aber er wird "
                             "nicht gespeichert. So: wahl = {}.run()".format(v, v), fname)

    # -------------------------------------------------- Tipps
    def _tips(self):
        if self.fragment:
            return
        if "lcdlib" not in self.imports and not any(
                e is self.lib.lcdlib for e in self.imports.values()):
            return
        last = self.tree.body[-1] if self.tree.body else None
        if isinstance(last, ast.Expr) and isinstance(last.value, ast.Call) \
                and isinstance(last.value.func, ast.Name) \
                and last.value.func.id in self.funcs and not last.value.args:
            g = last.value.func.id
            self.add("tipp", last, "Ganz unten lcdlib.run({}, globals()) statt {}() schreiben: "
                     "Bei einem Absturz steht dann in Thonny die Zeile und was man ändern "
                     "muss.".format(g, g))


class _Everything:
    def __contains__(self, item):
        return True


def pruefe(code, lib=None):
    """Code prüfen: Liste von Befunden (dict mit art, zeile, text, code, funktion)."""
    return Checker(code, lib).run()


def pruefe_text(text, lib=None):
    """Code aus einer Frage herausholen und prüfen. Zeilen zählen im Code."""
    code, start = extract_code(text)
    if not looks_like_code(code):
        return []
    try:
        ast.parse(code)
    except SyntaxError as e:
        # nur melden, wenn die Zeile wirklich nach Code aussieht (kein Text)
        lines = code.splitlines()
        bad = lines[e.lineno - 1] if e.lineno and e.lineno <= len(lines) else ""
        codeish = sum(1 for l in lines if _CODE_HINT.match(l))
        if codeish < 3 or not (_CODE_HINT.match(bad) or bad.startswith((" ", "\t"))):
            return []
    befunde = pruefe(code, lib)
    # Steht vor dem Code nur Leeres, ist es die ganze Datei: Zeilen wie in Thonny
    vorher = text.splitlines()[:start - 1]
    if start > 1 and all(not l.strip() for l in vorher):
        for b in befunde:
            if b["zeile"]:
                b["zeile"] += start - 1
    return befunde


# ================================================================ Kürzen für die KI
def kuerzen(code, befunde=(), frage="", max_chars=8000):
    """Langes Programm für die KI kürzen: Funktionen mit Befunden, Funktionen
    aus der Frage/dem Traceback und ihre direkten Nachbarn bleiben ganz, die
    anderen werden zu „def Name(…): …“. Code auf Modulebene bleibt.
    Gibt (code, gekürzt?) zurück."""
    if len(code) <= max_chars:
        return code, False
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code[:max_chars] + "\n# … (Rest abgeschnitten)", True
    lines = code.splitlines()
    funcs = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    lower = {n.lower(): n for n in funcs}
    rang = []                       # Reihenfolge: wichtigste zuerst

    def merke(name):
        if name in funcs and name not in rang:
            rang.append(name)
    schwer = [b for b in befunde if b.get("art") in ("fehler", "warnung")]
    for m in re.finditer(r"line (\d+), in (\w+)", frage):    # 1. Traceback
        merke(m.group(2))
    prosa = "\n".join(l for l in frage.splitlines() if not _CODE_HINT.match(l)
                      and not l.startswith((" ", "\t")))
    for w in re.findall(r"[A-Za-zÄÖÜäöüß_]\w*", prosa):  # 1. in der Frage genannt
        merke(lower.get(w.lower()))
    pflicht = list(rang)            # in Frage/Traceback genannt: immer ganz zeigen
    for b in schwer:                                    # 2. Fehler/Warnungen
        merke(b.get("funktion"))
    for b in schwer:                                    # 3. im Text (Kreis: A → B)
        for w in re.findall(r"[A-Za-zÄÖÜäöüß_]\w*", b.get("text", "")):
            merke(w)
    for b in befunde:                                   # 4. Hinweise
        merke(b.get("funktion"))
    for name in list(rang):                             # 5. Nachbarn
        f = funcs[name]
        for n in ast.walk(f):
            if isinstance(n, ast.Name) and n.id in funcs:
                merke(n.id)
    for name, f in funcs.items():
        if any(isinstance(n, ast.Name) and n.id in rang[:6] for n in ast.walk(f)):
            merke(name)

    def bauen(keep):
        out, pos = [], 0
        for node in tree.body:
            start = node.lineno - 1
            if getattr(node, "decorator_list", None):
                start = min(d.lineno for d in node.decorator_list) - 1
            end = node.end_lineno
            out.extend(lines[pos:start])
            if node in funcs.values() and node.name not in keep:
                params = ", ".join(x.arg for x in node.args.args)
                out.append("def {}({}): …   # Zeile {}–{}, hier gekürzt".format(
                    node.name, params, node.lineno, end))
            else:
                out.extend(lines[start:end])
            pos = end
        out.extend(lines[pos:])
        return re.sub(r"\n{3,}", "\n\n", "\n".join(out))
    keep = set()
    text = bauen(keep)
    for name in pflicht:
        test = bauen(keep | {name})
        if len(test) <= max_chars * 1.5:
            keep.add(name)
            text = test
    limit = max(max_chars, len(text))
    for name in rang:                    # gierig auffüllen, solange Platz ist
        if name in keep:
            continue
        test = bauen(keep | {name})
        if len(test) <= limit:
            keep.add(name)
            text = test
    if len(text) > max_chars * 1.5:
        text = text[:int(max_chars * 1.5)] + "\n# … (Rest abgeschnitten)"
    return text, True


def frage_fuer_ki(frage, befunde=(), max_code=8000):
    """Frage mit gekürztem Code für die KI. Text vor/nach dem Code bleibt."""
    code, start = extract_code(frage)
    if not looks_like_code(code) or len(code) <= max_code:
        return frage
    kurz, _ = kuerzen(code, befunde, frage, max_code)
    lines = frage.splitlines()
    n = len(code.splitlines())
    vorher = "\n".join(lines[:start - 1]).strip()
    nachher = "\n".join(lines[start - 1 + n:]).strip()
    teile = [vorher] if vorher else []
    teile.append("```python\n{}\n```\n(Langes Programm: Funktionen ohne Bezug zur Frage "
                 "sind gekürzt.)".format(kurz.strip("\n")))
    if nachher:
        teile.append(nachher)
    return "\n\n".join(teile)


# ================================================================ Befehle in Fragen
_REF = re.compile(r"\b(lcdlib|sound|piezo|oled|rtc|sd|transfer|menu|kb|tastatur|form|page|seite|liste)"
                  r"\.([A-Za-z_]\w*)")
_CALL = re.compile(r"\b([A-Za-z_]\w{3,})\s*\(")


def befehle_in(text, lib=None, limit=14):
    """Befehle, die in einer Frage vorkommen: (gefunden, gibt_es_nicht).
    gefunden = [Entry], gibt_es_nicht = [(name, [ähnliche])]."""
    lib = lib or library()
    found, missing, seen = [], [], set()

    def take(e):
        if e is not None and id(e) not in seen:
            seen.add(id(e))
            found.append(e)
    for base, attr in _REF.findall(text):
        name = base + "." + attr
        e = lib.lookup(name)
        if e is not None:
            take(e)
            continue
        if base in ("lcdlib",) + MODULES:
            mod = lib.lcdlib if base == "lcdlib" else lib.lcdlib.members.get(base)
            if mod is not None and not attr.startswith("_"):
                missing.append((name, _similar(attr, list(mod.members))))
    for word in _CALL.findall(text):
        e = lib.lcdlib.members.get(word)
        if e is not None and e.kind in ("func", "class", "inst"):
            take(e)
    for word in set(re.findall(r"\b[a-z]+_[a-z_]+\b|\b[a-z]{5,}\b", text)):
        e = lib.lcdlib.members.get(word)
        if e is not None and e.kind in ("func", "class", "inst") and word not in (
                "print", "clear", "value", "error", "update", "start", "status"):
            take(e)
    uniq = []
    for n, s in missing:
        if n not in [m[0] for m in uniq]:
            uniq.append((n, s))
    return found[:limit], uniq[:5]


def beschreibe(e):
    name = e.call_text().replace("lcdlib.lcdlib.", "lcdlib.")
    doc = first_sentence(e.doc) if e.doc else ""
    return "{}{}".format(name, " – " + doc if doc else "")


# ================================================================ Kommandozeile
ART = {"fehler": "FEHLER ", "warnung": "WARNUNG", "hinweis": "HINWEIS", "tipp": "TIPP   "}


def format_befunde(befunde):
    if not befunde:
        return "Keine Probleme gefunden."
    out = []
    for b in befunde:
        where = "Zeile {}".format(b["zeile"]) if b["zeile"] else ""
        if b["funktion"]:
            where += " (in {})".format(b["funktion"])
        out.append("{}  {}".format(ART[b["art"]], where.strip()))
        if b["code"]:
            out.append("         " + b["code"])
        out.append("         " + b["text"])
        out.append("")
    return "\n".join(out).rstrip()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) >= 2 and argv[0] == "--befehl":
        lib = library()
        e = lib.lookup(argv[1])
        if e is None:
            sim = _similar(argv[1].split(".")[-1], [x.name.split(".")[-1] for x in lib.all_entries()])
            print("Gibt es nicht.", "Meintest du: " + ", ".join(sim) if sim else "")
            return 1
        print(beschreibe(e))
        for m in sorted(e.members.values(), key=lambda x: x.name):
            print("   ", beschreibe(m))
        return 0
    if not argv:
        print(__doc__ or "python support/pruefer.py datei.py")
        return 1
    with open(argv[0], encoding="utf-8") as f:
        print(format_befunde(pruefe(f.read())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
