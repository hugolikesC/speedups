"""Read affine assignments with a small arithmetic parser."""

from itertools import repeat
from operator import add, mul, neg, sub


def _combine(a, op, b):
    # Integers are variable-free expressions. A tuple stays a row even
    # if all its coefficients happen to vanish through cancellation.
    if op == "*":
        if type(a) is int:
            if type(b) is int:
                return a * b
            a, b = b, a
        elif type(b) is not int:
            raise ValueError("multiplication needs a scalar")
        if b == 1:
            return a
        if b == 0:
            return (0,) * len(a)
        return tuple(map(mul, a, repeat(b)))

    if type(b) is int:
        if op == "-":
            b = -b
        if type(a) is int:
            return a + b
        return a[:-1] + (a[-1] + b,)
    if type(a) is int:
        if op == "-":
            return tuple(map(neg, b[:-1])) + (a - b[-1],)
        return b[:-1] + (a + b[-1],)
    return tuple(map(add if op == "+" else sub, a, b))


def _group(tokens, rows, end):
    # Complete each product before applying its leading additive sign.
    total = product = None
    sign = "+"
    while True:
        word = next(tokens, None)
        negative = word == "-"
        if negative:
            word = next(tokens, None)
        if word == "(":
            value = _group(tokens, rows, ")")
        elif word is not None and word.isdecimal():
            value = int(word)
        else:
            value = rows.get(word)
            if value is None:
                raise ValueError("expected a number, variable or parenthesis")
        if negative:
            value = -value if type(value) is int else tuple(map(neg, value))
        if product is not None:
            value = _combine(product, "*", value)
        op = next(tokens, None)
        if op == "*":
            product = value
            continue
        total = value if total is None else _combine(total, sign, value)
        if op == end:
            return total
        if op not in ("+", "-"):
            raise ValueError("expected an arithmetic operator")
        sign = op
        product = None


def _read(text, rows):
    text = text.strip()
    row = rows.get(text)
    if row is not None:
        return row
    if text.isdecimal() or (text.startswith("-") and text[1:].isdecimal()):
        return int(text)
    # Expressions in the input language have no strings, calls or
    # multi-character operators. Splitting at punctuation suffices.
    tokens = (text.replace("+", " + ").replace("-", " - ").replace("*", " * ")
              .replace("(", " ( ").replace(")", " ) ").split())
    # A single binary operation needs neither an iterator nor a group.
    if len(tokens) == 3 and tokens[1] in ("+", "-", "*"):
        left, op, right = tokens
        a = int(left) if left.isdecimal() else rows.get(left)
        b = int(right) if right.isdecimal() else rows.get(right)
        if a is None or b is None:
            raise ValueError("expected two operands")
        return _combine(a, op, b)
    return _group(iter(tokens), rows, None)


def parse(source, names):
    """Return the rows of one step in the caller's coordinate order."""
    d = len(names)
    zeros = (0,) * d
    unit = zeros + (1,) + zeros
    rows = {name: unit[d-i:2*d+1-i] for i, name in enumerate(names)}
    for line in source.splitlines():
        target, sep, text = line.partition("=")
        target = target.rstrip()
        if not sep or not target:
            raise ValueError("expected an assignment")
        if "," in target:
            pending = {}
            for name, part in zip(target.split(","), text.split(","), strict=True):
                name = name.strip()
                if name not in rows or name in pending:
                    raise ValueError("invalid parallel target")
                value = _read(part, rows)
                pending[name] = zeros + (value,) if type(value) is int else value
            rows.update(pending)
        else:
            op = target[-1]
            augmented = op in "+-*"
            if augmented:
                target = target[:-1].rstrip()
            if target not in rows:
                raise ValueError("unknown target")
            value = _read(text, rows)
            if augmented:
                value = _combine(rows[target], op, value)
            rows[target] = zeros + (value,) if type(value) is int else value

    # Updating existing keys preserves the initial order, including swaps.
    return tuple(rows.values())
