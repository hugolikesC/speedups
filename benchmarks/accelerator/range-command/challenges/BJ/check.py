"""Validate the fixed grammar and compare exact totals without executing text."""

from keyword import iskeyword
from math import comb
from os.path import dirname
import sys

sys.path.insert(0, dirname(__file__))
from stress import cases


def unsigned(text):
    assert text.isdecimal() and (text == "0" or not text.startswith("0"))
    return int(text)


def shape(text, indices, params, used):
    # Locate the outermost operation. Record size, height and degree only.
    level = 0
    add = product = None
    for pos, ch in enumerate(text):
        if ch == "(":
            level += 1
        elif ch == ")":
            level -= 1
            assert level >= 0
        elif level == 0 and ch in "+-":
            if ch == "-" and (pos == 0 or text[pos-1] in "+-*"):
                assert text[pos+1].isdigit()
            else:
                add = pos
        elif level == 0 and ch == "*":
            product = pos
    assert level == 0
    cut = add if add is not None else product
    if cut is not None:
        size, height, a = shape(text[:cut], indices, params, used)
        other, depth, b = shape(text[cut+1:], indices, params, used)
        degree = a + b if text[cut] == "*" else max(a, b)
        return 1 + size + other, 1 + max(height, depth), degree
    if text.startswith("("):
        assert text.endswith(")")
        return shape(text[1:-1], indices, params, used)
    if text in indices:
        return 1, 1, 1
    if text in params:
        used.add(text)
        assert abs(params[text]) <= 1000000
    elif text.startswith("-"):
        assert unsigned(text[1:]) <= 1000000
        return 2, 2, 0
    else:
        assert unsigned(text) <= 1000000
    return 1, 1, 0


def schema(text, params):
    assert type(text) is str and text.isascii() and text.isprintable()
    assert len(text) <= 1024 and text.startswith("sum(") and text.endswith(")")
    assert type(params) is dict
    for key, value in params.items():
        assert key.isascii() and key.isidentifier() and key[0].isalpha()
        assert not iskeyword(key) and type(value) is int
    body, *loops = text[4:-1].split(" for ")
    assert 1 <= len(loops) <= 5
    rows = []
    names, used = set(), set()
    for loop in loops:
        key, stop = loop.split(" in range(")
        assert len(key) == 1 and key.isalpha() and key not in names and key not in params
        assert stop.endswith(")")
        offset = None
        weights = {}
        for term in stop[:-1].split("+"):
            if term in params or term.isdecimal():
                assert offset is None
                if term in params:
                    used.add(term)
                    offset = params[term]
                else:
                    offset = unsigned(term)
                assert 0 <= offset <= 10**15
            else:
                factor = 1
                if "*" in term:
                    count, term = term.split("*")
                    factor = unsigned(count)
                assert term in names and 1 <= factor <= 8
                weights[term] = weights.get(term, 0) + factor
                assert weights[term] <= 8
        rows.append((offset or 0, weights))
        names.add(key)
    size, depth, degree = shape(body, names, params, used)
    assert used == set(params) and size <= 63 and depth <= 24
    assert degree + len(loops) <= 10
    return rows


def interpolate(values):
    # The two sides of each Lagrange basis product at nodes 0..d
    # reduce to binomial coefficients with alternating signs.
    n = 10**15
    d = len(values) - 1
    return sum(value * (-1)**(d-i) * comb(n, i) * comb(n-i-1, d-i)
               for i, value in enumerate(values))


def check():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    totals, bounds, sources = {}, {}, set()
    for entry in examples:
        assert type(entry) is tuple and len(entry) == 4
        label, source, params, answer = entry
        assert label.isascii() and label.islower() and all(w.isalpha() for w in label.split("-"))
        assert label not in totals and source not in sources and type(answer) is int
        bounds[label] = schema(source, params)
        sources.add(source)
        totals[label] = answer
    assert sum(len(rows) == 5 for rows in bounds.values()) >= 2
    assert sum(rows[0][0] == 10**15 for rows in bounds.values()) >= 2
    assert any(len(weights) >= 2 for rows in bounds.values() for _, weights in rows)
    for label, index in (("closed-lanes", 1), ("stopped-press", 3)):
        assert bounds[label][index] == (0, {}) and totals[label] == 0
    assert bounds["shift-overlap"][1] == (0, {"u": 2})
    assert bounds["shift-overlap"][3] == (0, {"v": 3, "w": 1})
    assert sum(value == 0 for value in totals.values()) == 2

    # Summing a linear expression over m affine bounds gives degree at most m+1.
    fees = tuple(sum(12*(v-u)-5 for v in range(n) for u in range(v))
                 for n in range(4))
    spans = tuple(sum(9*(k-r) for i in range(n) for j in range(n)
                      for k in range(i+j+1) for r in range(k)) for n in range(6))
    dates = tuple(sum(a-e-3 for a in range(n) for b in range(a) for c in range(b)
                      for d in range(c) for e in range(d)) for n in range(7))
    assert totals["revision-fees"] == interpolate(fees)
    assert totals["archive-spans"] == interpolate(spans)
    assert totals["review-dates"] == interpolate(dates)
    assert totals["stock-bands"] == sum(
        1000000 * (a+1) * (b-c) for a in range(5) for b in range(8*a) for c in range(2*a+b+1)
    )
    assert totals["kit-margins"] == sum(
        (a+1)*(b+1)*(c+1)*(d+1)*(e-d)
        for a in range(4) for b in range(a+2) for c in range(3)
        for d in range(b+c) for e in range(d+a+1)
    )
    assert totals["shift-overlap"] == sum(
        (u-v)*(w-x)-2 for u in range(6) for v in range(2*u)
        for w in range(v+2) for x in range(3*v+w)
    )
    print("Passed eight controls with empty second and fourth dimensions")


if __name__ == "__main__":
    check()
