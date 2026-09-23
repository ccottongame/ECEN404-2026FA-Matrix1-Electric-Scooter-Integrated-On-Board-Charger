"""Minimal KiCad s-expression reader/writer used by build_schematic.py.

Atoms are kept as raw text, so quoted strings keep their quotes and
round-trip unchanged.
"""

import re

_TOKEN = re.compile(r'\s*(\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+)', re.S)


def parse(text):
    stack = [[]]
    for m in _TOKEN.finditer(text):
        tok = m.group(1)
        if tok == '(':
            stack.append([])
        elif tok == ')':
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(tok)
    return stack[0]


def q(s):
    """Quote a Python string as a KiCad string atom."""
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def unq(atom):
    if atom.startswith('"'):
        return atom[1:-1].replace('\\"', '"').replace('\\n', '\n').replace('\\\\', '\\')
    return atom


def dump(node, indent=0):
    """Serialize with one nested list per line, KiCad style."""
    if not isinstance(node, list):
        return node
    pad = '\t' * indent
    if all(not isinstance(x, list) for x in node):
        return pad + '(' + ' '.join(node) + ')'
    head = []
    rest = []
    for x in node:
        if isinstance(x, list) or rest:
            rest.append(x)
        else:
            head.append(x)
    out = pad + '(' + ' '.join(head)
    for x in rest:
        out += '\n' + (dump(x, indent + 1) if isinstance(x, list) else '\t' * (indent + 1) + x)
    out += '\n' + pad + ')'
    return out


def find(node, key):
    for x in node:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def find_all(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]
