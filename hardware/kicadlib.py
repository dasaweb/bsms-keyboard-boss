"""Kleine Hilfsbibliothek: S-Ausdrücke lesen/schreiben und Symbole aus den KiCad-Bibliotheken holen.

Wird von make_schematic.py benutzt (läuft mit dem normalen Python in WSL, braucht kein KiCad-Python).
"""
import copy
import os

KICAD = "/mnt/c/Users/wbd/AppData/Local/Programs/KiCad/9.0/share/kicad"
SYMDIR = os.path.join(KICAD, "symbols")


class Q(str):
    """Zeichenkette, die beim Schreiben in Anführungszeichen gesetzt wird."""


def parse(text):
    pos = 0
    n = len(text)

    def skip():
        nonlocal pos
        while pos < n and text[pos] in " \t\r\n":
            pos += 1

    def node():
        nonlocal pos
        skip()
        c = text[pos]
        if c == "(":
            pos += 1
            out = []
            while True:
                skip()
                if text[pos] == ")":
                    pos += 1
                    return out
                out.append(node())
        if c == '"':
            pos += 1
            buf = []
            while text[pos] != '"':
                if text[pos] == "\\":
                    pos += 1
                    buf.append({"n": "\n", "t": "\t"}.get(text[pos], text[pos]))
                else:
                    buf.append(text[pos])
                pos += 1
            pos += 1
            return Q("".join(buf))
        start = pos
        while pos < n and text[pos] not in " \t\r\n()":
            pos += 1
        return text[start:pos]

    return node()


def dump(x, ind=0):
    if isinstance(x, list):
        if not x:
            return "()"
        simple = all(not isinstance(e, list) for e in x)
        if simple and len(x) <= 8:
            return "(" + " ".join(dump(e) for e in x) + ")"
        pad = "\t" * (ind + 1)
        parts = [dump(x[0], ind)]
        for e in x[1:]:
            parts.append("\n" + pad + dump(e, ind + 1) if isinstance(e, list) else " " + dump(e, ind + 1))
        return "(" + "".join(parts) + "\n" + "\t" * ind + ")"
    if isinstance(x, Q):
        return '"' + x.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(x, float):
        s = ("%.4f" % x).rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(x)


def find(lst, key):
    for e in lst:
        if isinstance(e, list) and e and e[0] == key:
            return e
    return None


def findall(lst, key):
    return [e for e in lst if isinstance(e, list) and e and e[0] == key]


_libs = {}


def _lib(name):
    if name not in _libs:
        with open(os.path.join(SYMDIR, name + ".kicad_sym"), encoding="utf-8") as f:
            tree = parse(f.read())
        _libs[name] = {e[1]: e for e in findall(tree, "symbol")}
    return _libs[name]


def _rename(sym, old, new):
    sym[1] = Q(new)
    for sub in findall(sym, "symbol"):
        if sub[1].startswith(old + "_"):
            sub[1] = Q(new + sub[1][len(old):])


def get_symbol(lib_id):
    """Liefert das Symbol als Liste, abgeleitete Symbole (extends) aufgelöst, Name = 'Lib:Name'."""
    lib, name = lib_id.split(":")
    syms = _lib(lib)
    sym = copy.deepcopy(syms[name])
    ext = find(sym, "extends")
    if ext:
        parent = copy.deepcopy(get_symbol(lib + ":" + ext[1]))
        pname = ext[1]
        parent[1] = Q(pname)
        _rename(parent, pname, name)
        props = {p[1]: p for p in findall(sym, "property")}
        for i, e in enumerate(parent):
            if isinstance(e, list) and e and e[0] == "property" and e[1] in props:
                parent[i] = props.pop(e[1])
        for p in props.values():
            parent.insert(-1, p)
        sym = parent
    sym[1] = Q(lib_id)
    return sym


def pins(sym, unit=1):
    """Pins als dict Nummer -> (name, x, y, rot, typ), Koordinaten im Symbolsystem (y nach oben)."""
    out = {}
    base = sym[1].split(":")[-1]
    for sub in findall(sym, "symbol"):
        tail = sub[1][len(base) + 1:] if sub[1].startswith(base + "_") else sub[1].split("_", 1)[-1]
        try:
            u = int(tail.split("_")[0])
        except ValueError:
            continue
        if u not in (0, unit):
            continue
        for p in findall(sub, "pin"):
            at = find(p, "at")
            num = find(p, "number")[1]
            name = find(p, "name")[1]
            out[str(num)] = (str(name), float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0, p[1])
    return out
