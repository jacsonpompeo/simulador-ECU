"""Parser/serializador mínimo de S-expressions do KiCad."""
import re

class Sym(str):
    """Átomo sem aspas."""
    pass

_tok = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))', re.S)

def parse(text):
    stack = [[]]
    pos = 0
    n = len(text)
    while pos < n:
        m = _tok.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                break
            raise ValueError("parse error at %d" % pos)
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            lst = stack.pop()
            stack[-1].append(lst)
        elif m.group(3):
            s = m.group(3)[1:-1]
            s = s.replace('\\"', '"').replace('\\\\', '\\')
            stack[-1].append(s)
        elif m.group(4):
            stack[-1].append(Sym(m.group(4)))
    return stack[0]

def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'

def dump(node, indent=0):
    if isinstance(node, list):
        if not node:
            return "()"
        simple = all(not isinstance(x, list) for x in node)
        if simple or len(dump_flat(node)) < 90:
            return dump_flat(node)
        out = "(" + " ".join(dump_atom(x) for x in node if not isinstance(x, list))
        # keep order: atoms first until first list
        out = "("
        first = True
        for x in node:
            if isinstance(x, list):
                out += "\n" + "  " * (indent + 1) + dump(x, indent + 1)
            else:
                out += ("" if first else " ") + dump_atom(x)
            first = False
        out += "\n" + "  " * indent + ")"
        return out
    return dump_atom(node)

def dump_flat(node):
    if isinstance(node, list):
        return "(" + " ".join(dump_flat(x) for x in node) + ")"
    return dump_atom(node)

def dump_atom(x):
    if isinstance(x, Sym):
        return str(x)
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, (int, float)):
        return fmt(x)
    return q(x)

def fmt(v):
    if isinstance(v, int):
        return str(v)
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    if s == "-0":
        s = "0"
    return s

def find(node, key):
    for x in node:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None

def findall(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]
