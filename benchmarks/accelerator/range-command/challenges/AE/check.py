"""Check the source grammar as text and verify the totals independently."""

import sys
from keyword import iskeyword
from math import comb
from os.path import dirname

sys.path.insert(0, dirname(__file__))
from stress import cases


def decimal(text):
    assert text.isascii() and text.isdigit() and (text == "0" or text[0] != "0")
    return int(text)


def shape(text, variables, params):
    # This parser only counts nodes, nesting and degree. It does not run
    # the expression or build an executable representation.
    tokens = text.replace("(", " ( ").replace(")", " ) ").split()
    position = 0
    used = set()

    def atom():
        nonlocal position
        token = tokens[position]
        position += 1
        if token == "(":
            result = group(0)
            assert tokens[position] == ")"
            position += 1
            return result
        if token in variables:
            return 1, 1, 1
        if token in params:
            used.add(token)
            return 1, 1, 0
        negative = token.startswith("-")
        assert decimal(token[1:] if negative else token) <= 10**6
        return 1 + negative, 1 + negative, 0

    def group(level):
        nonlocal position
        if level == 2:
            return atom()
        ops = ("+", "-") if level == 0 else ("*",)
        count, depth, degree = group(level + 1)
        while position < len(tokens) and tokens[position] in ops:
            position += 1
            more, height, power = group(level + 1)
            count += 1 + more
            depth = max(depth, height) + 1
            degree = degree + power if level else max(degree, power)
        return count, depth, degree

    nodes, depth, degree = group(0)
    assert position == len(tokens) and used == set(params)
    assert nodes <= 63 and depth <= 24 and degree + len(variables) <= 10


def structure(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert source.startswith("sum(") and source.endswith(")") and len(source) <= 1024
    assert type(params) is dict
    for name, value in params.items():
        assert type(name) is str and name.isascii() and name.isalpha() and not iskeyword(name)
        assert type(value) is int and abs(value) <= 10**6
    body, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    variables = set()
    rows = []
    for clause in clauses:
        var, stop = clause.split(" in range(")
        assert len(var) == 1 and var.isalpha() and not iskeyword(var)
        assert var not in variables and var not in params and stop.endswith(")")
        constant = None
        slopes = {}
        for item in stop[:-1].split(" + "):
            if item.isdigit():
                assert constant is None
                constant = decimal(item)
                assert constant <= 10**15
            else:
                if " * " in item:
                    multiplier, previous = item.split(" * ")
                    factor = decimal(multiplier)
                else:
                    previous, factor = item, 1
                assert previous in variables and 1 <= factor <= 8
                slopes[previous] = slopes.get(previous, 0) + factor
                assert slopes[previous] <= 8
        variables.add(var)
        rows.append((constant or 0, slopes))
    shape(body, variables, params)
    return rows


def extrapolate(count, term):
    # An outer slice has degree at most nine. Sum each Newton basis term
    # by the hockey-stick identity and check that difference ten vanishes.
    values = [term(i) for i in range(11)]
    answer = 0
    for order in range(10):
        answer += comb(count, order + 1) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    return answer


def squares(count, origin):
    return (count * (count - 1) * (2 * count - 1) // 6
            - origin * count * (count - 1) + count * origin**2)


def control(label, rows, p):
    n = rows[0][0]
    if label == "moment-drift":
        return extrapolate(n, lambda i: p["weight"] * (i**9 - (i + 1)**9))
    if label == "slot-gaps":
        def schedules(a):
            total = 0
            for b in range(a):
                for c in range(b):
                    for d in range(c):
                        for e in range(d):
                            gaps = p["early"] * (a - b)**2 + p["late"] * (d - e)**2
                            total += gaps * (a - e)**2 * (b - d) - 1
            return total
        return extrapolate(n, schedules)
    if label == "ramp-credit":
        def row(i):
            return sum(p["fee"] * (2 * j + 1) + p["rebate"] * i - p["offset"]
                       for j in range(3 + 8 * i))
        return extrapolate(n, row)
    if label == "empty-trays":
        assert rows[1:3] == [(1, {}), (0, {"j": 8})]
        return 0
    if label == "lot-margin":
        assert n == 3
        return sum((p["sale"] * (a + c) - p["handling"] * (b + d)) * (e + 1)
                   + p["correction"]
                   for a in range(n) for b in range(1 + a) for c in range(1 + b)
                   for d in range(2 * a + b) for e in range(1 + a + 2 * c + d))
    if label == "meter-deltas":
        assert n == 7
        total = 0
        for i in range(n):
            for j in range(2 + i):
                size = 3 + 2 * i + 3 * j
                total += p["charge"] * squares(size, i) - p["credit"] * squares(size, j) - 7 * size
        return total
    if label == "pair-bias":
        assert rows[1] == (n, {})
        return extrapolate(n, lambda x: extrapolate(
            n, lambda y: (x - y)**3 * (x + y + p["bias"])))
    assert label == "calibration"
    def residual(i):
        z = p["gain"] * i
        return z**2 - (z + 1) * (z - 1)
    return extrapolate(n, residual)


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    labels, sources = set(), set()
    largest = five = 0
    mixed = negative = False
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert type(label) is str and label.isascii() and 0 < len(label) <= 20
        assert all(word.isalpha() and word.islower() for word in label.split("-"))
        assert label not in labels and source not in sources and type(expected) is int
        labels.add(label)
        sources.add(source)
        rows = structure(source, params)
        five += len(rows) == 5
        largest += rows[0][0] == 10**15
        mixed |= any(len(slopes) >= 2 for _, slopes in rows)
        negative |= expected < 0
        assert control(label, rows, params) == expected, label
    assert largest >= 2 and five >= 2 and mixed and negative
    print("Verified all eight source shapes and independent integer totals.")


if __name__ == "__main__":
    check()
