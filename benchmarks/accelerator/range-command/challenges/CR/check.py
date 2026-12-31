"""Validate the syntax as data and check the eight separate models."""

import sys
from itertools import combinations, product
from keyword import iskeyword
from math import comb, prod
from os.path import dirname

sys.path.insert(0, dirname(__file__))
from stress import cases


def decimal(text):
    assert text.isascii() and text.isdecimal()
    assert len(text) == 1 or not text.startswith("0")
    return int(text)


def expression_size(body, names, params):
    # This parser tracks node count, depth and degree only.
    for symbol in "+-*()":
        body = body.replace(symbol, " " + symbol + " ")
    tokens = body.split()
    used = set()
    index = 0

    def parse(level):
        nonlocal index
        if level < 2:
            ops = ("+", "-") if level == 0 else ("*",)
            count, depth, degree = parse(level + 1)
            while index < len(tokens) and tokens[index] in ops:
                op = tokens[index]
                index += 1
                c, h, d = parse(level + 1)
                count += c + 1
                depth = 1 + max(depth, h)
                degree = degree + d if op == "*" else max(degree, d)
            return count, depth, degree
        token = tokens[index]
        index += 1
        if token == "(":
            info = parse(0)
            assert tokens[index] == ")"
            index += 1
            return info
        if token in names:
            return 1, 1, 1
        if token in params:
            used.add(token)
            return 1, 1, 0
        if token == "-":
            assert decimal(tokens[index]) <= 1000000
            index += 1
            return 2, 2, 0
        assert decimal(token) <= 1000000
        return 1, 1, 0

    facts = parse(0)
    assert index == len(tokens) and used == set(params)
    return facts


def shape(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for key, value in params.items():
        assert type(key) is str and key.isascii() and key.isidentifier()
        assert key[0].isalpha() and not iskeyword(key)
        assert type(value) is int and abs(value) <= 1000000
    body, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    names, rows = [], []
    for clause in clauses:
        name, stop = clause.split(" in range(")
        assert len(name) == 1 and name.isalpha() and name not in names
        assert name not in params and stop.endswith(")")
        offset, *terms = stop[:-1].split(" + ")
        row = [decimal(offset)] + [0] * len(names)
        assert row[0] <= 10**15
        for term in terms:
            fields = term.split(" * ")
            assert len(fields) in (1, 2) and fields[-1] in names
            weight = 1 if len(fields) == 1 else decimal(fields[0])
            assert 1 <= weight <= 8
            j = 1 + names.index(fields[-1])
            row[j] += weight
            assert row[j] <= 8
        rows.append(tuple(row))
        names.append(name)
    count, depth, degree = expression_size(body, names, params)
    assert count <= 63 and depth <= 24 and degree + len(names) <= 10
    return rows


def extrapolate(values, n):
    # Seven small samples suffice for both polynomials of degree six.
    total = 0
    for k in range(len(values)):
        total += comb(n, k) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    return total


def independent(label, rows, p):
    n = rows[0][0]
    if label == "catalog-credit":
        # The difference of consecutive falling products of length ten.
        return -1000000 * p["lots"] * prod(range(n - 9, n + 1)) // 10
    if label == "mirror-debit":
        # Pairing j with 2*i-j cancels every odd power.
        assert rows[1] == (1, 2)
        return -n * (1 + (2 * n - 1)) // 2
    if label == "shipment-span":
        samples = [sum(v[0] - v[-1] for v in combinations(range(k), 5))
                   for k in range(7)]
        return p["fee"] * p["units"] * extrapolate(samples, n)
    if label == "render-credit":
        samples = [sum(j**5 for j in range(1, k + 1)) for k in range(7)]
        base, *slopes = rows[-1]
        total = 0
        for flags in product((0, 1), repeat=4):
            stop = base + sum(a * x for a, x in zip(slopes, flags))
            total += extrapolate(samples, stop)
        return p["credit"] * p["runs"] * total
    if label == "panel-loss":
        total = 0
        for i in range(n):
            side = (i + 1) * p["scale"]**4
            assert side**2 > 2**128
            total += (side - 1) * (side + 1) - side**2
        return total
    if label == "empty-shift":
        assert not any(rows[-1])
        return 0
    if label == "return-adjustment":
        # Collapse the two innermost sums using squares and triangular numbers.
        total = 0
        for i in range(n):
            for j in range(1 + 2 * i):
                a, b = i + 3 * j, 2 + 4 * i + j
                square = a * (a - 1) * (2 * a - 1) // 6 - i * a * (a - 1) + a * i**2
                total += p["rebate"] * p["volume"]**3 * square * (b * (b + 1) // 2)
                total += p["adjustment"] * (i - j) * a * b
        return total
    assert label == "storage-release"
    assert p["edge"] == 32768 and [row[0] for row in rows] == [2, 2, 2]
    return -(2**63) - 1


def main():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    labels, sources = set(), set()
    five = huge = negative = 0
    empty_inner = multi_index = False
    for item in suite:
        assert type(item) is tuple and len(item) == 4
        label, source, params, answer = item
        assert type(label) is str and label.isascii() and len(label) <= 32
        assert all(part.isalpha() and part.islower() for part in label.split("-"))
        assert label not in labels and source not in sources
        labels.add(label)
        sources.add(source)
        rows = shape(source, params)
        assert type(answer) is int and answer == independent(label, rows, params), label
        five += len(rows) == 5
        huge += rows[0][0] == 10**15
        negative += answer < 0
        empty_inner |= any(not any(row) for row in rows[1:])
        multi_index |= any(sum(c > 0 for c in row[1:]) >= 2 for row in rows)
    assert five >= 2 and huge >= 2 and negative == 7
    assert empty_inner and multi_index
    assert cases() == suite
    print("Checked eight distinct shapes and all eight independent totals")


if __name__ == "__main__":
    main()
