"""Check source shape without evaluating it, then check the eight totals."""

import os
import re
import sys
from itertools import combinations
from keyword import iskeyword
from math import comb

sys.path.insert(0, os.path.dirname(__file__))
from stress import cases


def expression_shape(text, loops, params):
    # The parser returns degree, node count and depth only.
    tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9]*|[0-9]+|[^ ]", text)
    pos = 0
    used = set()

    def atom():
        nonlocal pos
        token = tokens[pos]
        pos += 1
        if token == "(":
            info = addition()
            assert tokens[pos] == ")"
            pos += 1
            return info
        if token == "-":
            token = tokens[pos]
            pos += 1
            assert token.isdigit()
        if token.isdigit():
            assert str(int(token)) == token and int(token) <= 10**6
            return 0, 1, 1
        if token in loops:
            return 1, 1, 1
        assert token in params
        used.add(token)
        return 0, 1, 1

    def binary(parse, ops):
        nonlocal pos
        degree, count, depth = parse()
        while pos < len(tokens) and tokens[pos] in ops:
            op = tokens[pos]
            pos += 1
            right, size, height = parse()
            degree = degree + right if op == "*" else max(degree, right)
            count += size + 1
            depth = max(depth, height) + 1
        return degree, count, depth

    def product():
        return binary(atom, ("*",))

    def addition():
        return binary(product, ("+", "-"))

    degree, count, depth = addition()
    assert pos == len(tokens) and used == set(params)
    assert degree + len(loops) <= 10 and count <= 63 and depth <= 24


def check_source(source, params):
    assert type(source) is str and 0 < len(source) <= 1024
    assert re.fullmatch(r"[ -~]+", source) and source.startswith("sum(")
    assert source.endswith(")")
    expr, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    loops = set()
    empty_inner = False
    mixed = False
    for clause in clauses:
        part = re.fullmatch(r"([a-zA-Z]) in range\((.+)\)", clause)
        assert part
        index, stop = part.groups()
        assert index not in loops
        factors = dict.fromkeys(loops, 0)
        offset = None
        for term in stop.split(" + "):
            if re.fullmatch(r"0|[1-9][0-9]*", term):
                assert offset is None and int(term) <= 10**15
                offset = int(term)
            else:
                parsed = re.fullmatch(r"(?:([1-8]) \* )?([a-zA-Z])", term)
                assert parsed
                scale, name = parsed.groups()
                assert name in loops
                factors[name] += int(scale or "1")
                assert factors[name] <= 8
        if sum(factor > 0 for factor in factors.values()) >= 2:
            mixed = True
        if not loops:
            outer = offset
            assert outer and outer > 0
        elif not offset:
            # For these cases an all-zero prefix exists up to the first such stop.
            empty_inner = True
        loops.add(index)

    assert type(params) is dict
    for key, value in params.items():
        assert type(key) is str and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9]*", key)
        assert not iskeyword(key) and key not in loops
        assert type(value) is int and abs(value) <= 10**6
    expression_shape(expr, loops, params)
    return len(loops), outer, empty_inner, mixed


def extrapolate(prefix, degree, n):
    # Two extra samples must have vanishing differences of order degree + 1.
    row = [prefix(t) for t in range(degree + 3)]
    value = 0
    for order in range(degree + 1):
        value += row[0] * comb(n, order)
        row = [b - a for a, b in zip(row, row[1:])]
    assert row == [0, 0]
    return value


def check_totals(totals):
    n = 10**15

    def credit(t):
        return sum((i + 1) * (1000000 - i) * (i + 1) for i in range(t))

    def cuts(t):
        return sum((i + 1) * (i - j) * (k + 1) * (k - l) * (m + 1)
                   for m, l, k, j, i in combinations(range(t), 5))

    assert totals["deadline-credit"] == extrapolate(credit, 4, n) < 0
    assert totals["edit-cuts"] == extrapolate(cuts, 10, n) > 2**128

    shelves = 0
    for a in range(4):
        for b in range(a + 2):
            left = (a + 1) * (a + 2 - b)
            for c in range(2 * b + 1):
                for d in range(a + c):
                    right = (c + 1) * (a + c - d)
                    shelves += left * right * comb(b + d + 1, 2)
    assert totals["shelf-layouts"] == shelves > 0

    assert totals["shift-balance"] == sum(
        (i + 1) * (17 - j) * (2 * k - i - j)
        for i in range(17) for j in range(17) for k in range(i + j + 1)
    )
    assert totals["empty-packs"] == sum(
        (i + 1) * (7 - j) * (k + 1)
        for i in range(1) for j in range(8 * i + 1) for k in range(i + j)
    )
    assert totals["colour-mix"] == (65537**4 << 60)

    freight = 0
    for i in range(6):
        for j in range(2 * i + 1):
            length = 8 * i + 3 * j + 2
            first = (i + 1) * length - 9 * (j + 1)
            freight += length * first - (i + j + 2) * comb(length, 2)
    assert totals["freight-slots"] == freight

    # Reflect the triangle, then add the diagonal to count it twice.
    powers = [x**4 for x in range(1, 49)]
    assert 2 * totals["tile-loss"] == sum(powers)**2 + sum(x*x for x in powers)


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    totals = {}
    sources = set()
    shapes = []
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, source, params, answer = case
        assert type(label) is str and re.fullmatch(r"[a-z]+(?:-[a-z]+)*", label)
        assert label not in totals and source not in sources and type(answer) is int
        totals[label] = answer
        sources.add(source)
        shapes.append(check_source(source, params))
    assert sum(d == 5 for d, _, _, _ in shapes) >= 2
    assert sum(outer == 10**15 for _, outer, _, _ in shapes) >= 2
    assert any(empty for _, _, empty, _ in shapes)
    assert any(mixed for _, _, _, mixed in shapes)
    assert any(x < 0 for _, _, params, _ in batch for x in params.values())
    check_totals(totals)
    print("All eight source shapes and independent totals passed.")


if __name__ == "__main__":
    main()
