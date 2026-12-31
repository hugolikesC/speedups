"""Check the fixed grammar and independent combinatorial controls."""

from itertools import combinations, combinations_with_replacement
from keyword import iskeyword
from math import comb
from os.path import dirname
import sys


sys.path.insert(0, dirname(__file__))
from stress import cases


def digits(token):
    return token.isdecimal() and str(int(token)) == token


def shape(text, names, params, used):
    # Only structural metrics are computed. These examples use signed
    # parameters and binary subtraction, with no unary operators.
    for symbol in "+-*()":
        text = text.replace(symbol, " " + symbol + " ")
    words = text.split()
    precedence = {"+": 1, "-": 1, "*": 2}
    cursor = 0

    def measure(minimum):
        nonlocal cursor
        word = words[cursor]
        cursor += 1
        if word == "(":
            nodes, depth, degree = measure(1)
            assert words[cursor] == ")"
            cursor += 1
        else:
            nodes, depth, degree = 1, 1, int(word in names)
            if word in params:
                used.add(word)
                assert abs(params[word]) <= 1_000_000
            elif word not in names:
                assert digits(word) and int(word) <= 1_000_000
        while cursor < len(words) and precedence.get(words[cursor], 0) >= minimum:
            symbol = words[cursor]
            cursor += 1
            size, height, order = measure(precedence[symbol] + 1)
            nodes += size + 1
            depth = 1 + max(depth, height)
            degree = degree + order if symbol == "*" else max(degree, order)
        return nodes, depth, degree

    count, height, degree = measure(1)
    assert cursor == len(words) and count <= 63 and height <= 24
    assert degree + len(names) <= 10
    return degree + len(names)


def schema(source, params):
    assert type(source) is str and source.isascii() and source.isprintable() and len(source) <= 1024
    assert source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for name, value in params.items():
        assert type(name) is str and name.isascii() and name.isidentifier()
        assert name[0].isalpha() and not iskeyword(name) and type(value) is int
    formula, *loops = source[4:-1].split(" for ")
    assert 1 <= len(loops) <= 5 and loops[0].endswith(" in range(n)")
    widest = 0
    names, used = set(), set()
    for loop in loops:
        name, stop = loop.split(" in range(")
        assert len(name) == 1 and name.isalpha() and name not in names and name not in params
        assert stop.endswith(")")
        weights = dict.fromkeys(names, 0)
        offsets = []
        for term in stop[:-1].split("+"):
            if term in names:
                weights[term] += 1
            elif "*" in term:
                k, earlier = term.split("*")
                assert digits(k) and 1 <= int(k) <= 8 and earlier in names
                weights[earlier] += int(k)
            elif term in params:
                used.add(term)
                offsets.append(params[term])
            else:
                assert digits(term)
                offsets.append(int(term))
        assert len(offsets) <= 1 and all(0 <= x <= 10**15 for x in offsets)
        assert all(v <= 8 for v in weights.values())
        widest = max(widest, sum(v > 0 for v in weights.values()))
        names.add(name)
    order = shape(formula, names, params, used)
    assert used == set(params)
    return order, widest


def tiny(label, n, params):
    # Enumerate at most ten possible cut positions per axis. The formulas
    # below are independent of the large-case moment calculations.
    levels = range(n)
    if label == "bundle-fees":
        return params["fee"] * sum((a-b)*(b-c)*(c-d)*(d-e)*e
                                  for e, d, c, b, a in combinations_with_replacement(levels, 5))
    if label == "station-rebates":
        return sum(params["hold"]*(b-c-1)*(d-e-1)
                   - params["rebate"]*(a-b-1)*(a-b-2)*(c-d-1)*e*(e-1)
                   for e, d, c, b, a in combinations(levels, 5))
    if label == "sample-reviews":
        return sum(3 * ((a-b)*b)**4 for b, a in combinations_with_replacement(levels, 2))
    triples = combinations_with_replacement(levels, 3)
    if label == "offset-balance":
        return sum(720_000_000*(a-2*b+c)*comb(c, 6) - c - 3 for c, b, a in triples)
    if label == "window-cost":
        return sum(2*t+1 for c, b, a in triples for t in range(8*a+3*b+c+2))
    raise AssertionError(label)


def extrapolate(label, params, order):
    # Each summation increases the polynomial degree by at most one.
    values = [tiny(label, n, params) for n in range(order + 1)]
    total = 0
    for k in range(order + 1):
        total += values[0] * comb(params["n"], k)
        values = [b-a for a, b in zip(values, values[1:])]
    return total


def main():
    rows = cases()
    assert type(rows) is tuple and len(rows) == 8
    labels, sources = set(), set()
    max_width = 0
    for row in rows:
        assert type(row) is tuple and len(row) == 4
        label, source, params, expected = row
        assert label.isascii() and label.islower() and all(part.isalpha() for part in label.split("-"))
        assert label not in labels and source not in sources and type(expected) is int
        labels.add(label)
        sources.add(source)
        order, width = schema(source, params)
        max_width = max(max_width, width)
        if label == "no-couriers":
            assert params["slots"] == 0 and " in range(slots)" in source
            control = 0
        elif label == "turnaround":
            assert params["n"] == 7
            control = sum(params["fee"]*(a-b+1)*(b-c+1)*(p-q)
                          for a in range(7) for b in range(a+1) for c in range(b+1)
                          for p in range(a+b+1) for q in range(p+c))
        elif label == "held-stock":
            n = params["n"]
            assert params["stock"] == n-1
            control = 4*comb(n+2, 9) - params["waste"]*comb(n+2, 3)
        else:
            control = extrapolate(label, params, order)
        assert control == expected, (label, expected, control)
    assert sum(source.count(" for ") == 5 for source in sources) >= 2
    assert sum(p["n"] == 10**15 for _, _, p, _ in rows) >= 2
    assert max_width >= 2
    print("Checked eight schemas and all eight independent controls")


if __name__ == "__main__":
    main()
