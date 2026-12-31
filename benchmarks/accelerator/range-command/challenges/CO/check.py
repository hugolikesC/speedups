"""Check the input grammar and totals without executing a source string."""

import keyword
import os
import sys
from math import comb

sys.path.insert(0, os.path.dirname(__file__))
from stress import cases


def decimal(text, maximum):
    assert text.isdecimal() and str(int(text)) == text and int(text) <= maximum
    return int(text)


def bound(stop, previous):
    constant = None
    weights = {}
    for term in stop.split(" + "):
        if term.isdecimal():
            assert constant is None
            constant = decimal(term, 10**15)
            continue
        scale, sep, name = term.partition("*")
        if not sep:
            scale, name = "1", term
        weight = decimal(scale, 8)
        assert weight and name in previous
        weights[name] = weights.get(name, 0) + weight
        assert weights[name] <= 8
    return constant or 0, weights


def expression_shape(text, variables, params):
    # These examples separate binary operators with spaces.
    tokens = iter(text.replace("(", " ( ").replace(")", " ) ").split() + [""])
    token = next(tokens)
    priority = {"+": 1, "-": 1, "*": 2}
    used = set()

    def read(level):
        nonlocal token
        atom, token = token, next(tokens)
        size = depth = 1
        if atom == "(":
            degree, size, depth = read(1)
            assert token == ")"
            token = next(tokens)
        elif atom in variables:
            degree = 1
        elif atom in params:
            used.add(atom)
            degree = 0
        else:
            decimal(atom.removeprefix("-"), 10**6)
            if atom.startswith("-"):
                size = depth = 2
            degree = 0
        while priority.get(token, 0) >= level:
            op, token = token, next(tokens)
            rhs, count, height = read(priority[op] + 1)
            degree = degree + rhs if op == "*" else max(degree, rhs)
            size += count + 1
            depth = max(depth, height) + 1
        return degree, size, depth

    degree, size, depth = read(1)
    assert token == "" and used == set(params)
    assert size <= 63 and depth <= 24 and degree + len(variables) <= 10


def validate(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for name, value in params.items():
        assert type(name) is str and name.isascii() and name.isalpha()
        assert not keyword.iskeyword(name) and name not in ("sum", "range")
        assert type(value) is int and abs(value) <= 10**6
    body, *loops = source[4:-1].split(" for ")
    assert 1 <= len(loops) <= 5
    previous, bounds = set(), []
    for loop in loops:
        name, rest = loop.split(" in range(")
        assert len(name) == 1 and name.isalpha() and rest.endswith(")")
        assert name not in params and name not in previous
        bounds.append(bound(rest[:-1], previous))
        previous.add(name)
    expression_shape(body, previous, params)
    return bounds


def extend(n, row):
    # Sum the Newton basis over the first n indices. All four per-index
    # totals have degree at most three, leaving extra samples for checks.
    values = [row(i) for i in range(7)]
    total = 0
    for degree in range(4):
        total += values[0] * comb(n, degree + 1)
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0, 0]
    return total


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8 and data == cases()
    limits, answers, sources = {}, {}, set()
    for case in data:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert type(label) is str and label.isascii() and label.islower()
        assert all(word.isalpha() for word in label.split("-"))
        assert label not in answers and source not in sources and type(expected) is int
        limits[label] = validate(source, params)
        answers[label] = expected
        sources.add(source)
    n = 10**15
    assert sum(len(b) == 5 for b in limits.values()) >= 2
    assert sum(b[0][0] == n for b in limits.values()) >= 2
    assert any(len(w) >= 2 for b in limits.values() for _, w in b)
    assert limits["pallet-labels"][-1] == (0, {})
    retired = limits["retired-rates"]
    assert retired[1] == (1, {}) and retired[3] == (0, {"j": 7})

    reference = {
        "pallet-labels": 0,
        "retired-rates": 0,
        "shelf-upgrades": extend(n, lambda i: sum(
            7 * (1 + m) * (1 + i) - 11 for j in range(2) for k in range(3)
            for l in range(j) for m in range(k + 2*l + 1))),
        "tier-rebate": extend(n, lambda i: sum(
            23 + 8 * (j - k) for j in range(i) for k in range(2*i))),
        "riser-cable": extend(n - 1, lambda i: sum(
            19 * (1 + k) for j in range(4) for k in range(8*i + 8*j))),
        "nested-crates": sum(
            (i+1) * (j+1) * (k+1) * (l+1) * (m+1) - 7
            for i in range(4) for j in range(i+1) for k in range(j)
            for l in range(k+i) for m in range(l+j)),
        "dock-slots": sum(
            -3*j - 11 + (l-k)**2 for i in range(5) for j in range(3)
            for k in range(2*j) for l in range(i+k)),
        "centred-payouts": extend(n, lambda i: sum(
            (2*k + 1 - i - j) * (i + 1000000) + j
            for j in range(2) for k in range(i+j))),
    }
    assert set(answers) == set(reference)
    for label, total in reference.items():
        assert answers[label] == total, label
    print("Verified eight range sums and their input constraints.")


if __name__ == "__main__":
    check()
