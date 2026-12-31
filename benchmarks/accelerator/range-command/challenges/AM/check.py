"""Check the grammar structurally and verify answers from separate arithmetic."""

from itertools import combinations
from keyword import iskeyword
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def decimal(word):
    assert word.isdecimal() and (word == "0" or not word.startswith("0"))
    return int(word)


def formula_shape(text, indices, params, used):
    # Read only degrees, tree sizes and depths. No expression values are used.
    for symbol in "()+-*":
        text = text.replace(symbol, " " + symbol + " ")
    words = text.split()
    cursor = 0
    precedence = {"+": 1, "-": 1, "*": 2}

    def shape(minimum):
        nonlocal cursor
        word = words[cursor]
        cursor += 1
        if word == "(":
            degree, size, depth = shape(1)
            assert words[cursor] == ")"
            cursor += 1
        else:
            size = depth = 1
            degree = 0
            if word in indices:
                degree = 1
            elif word in params:
                used.add(word)
                assert abs(params[word]) <= 1000000
            else:
                if word == "-":
                    word = words[cursor]
                    cursor += 1
                    size = depth = 2
                assert decimal(word) <= 1000000
        while cursor < len(words):
            op = words[cursor]
            level = precedence.get(op, 0)
            if level < minimum:
                break
            cursor += 1
            other, nodes, height = shape(level + 1)
            degree = degree + other if op == "*" else max(degree, other)
            size += nodes + 1
            depth = 1 + max(depth, height)
        return degree, size, depth

    degree, size, depth = shape(1)
    assert cursor == len(words) and degree + len(indices) <= 10
    assert size <= 63 and depth <= 24


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, source, params, expected = case
    assert type(label) is str and label.isascii() and label.islower()
    assert all(word.isalpha() for word in label.split("-"))
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(expected) is int and type(params) is dict
    for name, value in params.items():
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not iskeyword(name) and name not in ("sum", "range")
        assert type(value) is int
    formula, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    seen, used = set(), set()
    stops = []
    for clause in clauses:
        name, stop = clause.split(" in range(")
        assert len(name) == 1 and name.isalpha() and name not in seen and name not in params
        assert stop.endswith(")") and "(" not in stop and ")" not in stop[:-1]
        weights = {}
        offset = None
        for term in stop[:-1].replace(" ", "").split("+"):
            if term in params or term.isdecimal():
                assert offset is None
                if term in params:
                    offset = params[term]
                    used.add(term)
                else:
                    offset = decimal(term)
                assert 0 <= offset <= 10**15
            else:
                factor, star, index = term.rpartition("*")
                assert index in seen
                weight = decimal(factor) if star else 1
                weights[index] = weights.get(index, 0) + weight
                assert weight >= 1 and weights[index] <= 8
        seen.add(name)
        stops.append((offset or 0, len(weights)))
    formula_shape(formula, seen, params, used)
    assert used == set(params)
    return stops


def extrapolate(n, degree, values):
    # Summing over affine stops raises polynomial degree by at most one
    # per loop. Check two differences beyond the required coefficients.
    assert len(values) == degree + 3
    result = 0
    for k in range(degree + 1):
        result += comb(n, k) * values[0]
        values = tuple(y - x for x, y in zip(values, values[1:]))
    assert values == (0, 0)
    return result


def verify_totals(records):
    n = 10**15
    values = tuple(sum((a + 1) * (b - a) * (c - b) * (d - c) * (e - d)
                       for a, b, c, d, e in combinations(range(t), 5)) for t in range(13))
    assert extrapolate(n, 10, values) == records["rollout-gaps"][3]

    _, _, p, answer = records["credit-aging"]
    values = tuple(sum(p["credit"] - p["debit"] * k
                       for i in range(t) for j in range(i) for k in range(8 * j))
                   for t in range(7))
    assert extrapolate(n, 4, values) == answer

    _, _, p, answer = records["invoice-window"]
    total = 0
    for i in range(p["days"]):
        for j in range(i + 1):
            for k in range(j):
                for l in range(k):
                    for m in range(k + l):
                        total += (i - k) * (p["price"] * (j + 1) - m)
    assert total == answer
    assert records["idle-station"][3] == 0

    _, _, p, answer = records["tile-area"]
    spans = tuple(sum(width * (t - width) for width in range(1, t)) for t in range(6))
    assert extrapolate(p["columns"], 3, spans) * extrapolate(p["rows"], 3, spans) == answer

    _, _, p, answer = records["tool-wear"]
    one = 0
    for j in range(5):
        for k in range(4):
            length = 8 * j + 7 * k
            one += length * (length - 1) * (2 * length - 1) // 6 - p["allowance"] * length
    assert one * comb(p["runs"] + 1, 2) == answer

    _, _, p, answer = records["balanced-slots"]
    values = tuple(sum((2 * l - j - k + 1) * i**5 + p["adjust"]
                       for i in range(t) for j in range(i + 1)
                       for k in range(j + 1) for l in range(j + k)) for t in range(13))
    assert extrapolate(p["size"], 10, values) == answer

    _, _, p, answer = records["panel-count"]
    values = tuple(sum((2 * j + 1) * (i + 1) for i in range(2)
                       for j in range(8 * i + base)) for base in range(5))
    assert extrapolate(p["base"], 2, values) == answer


if __name__ == "__main__":
    tests = cases()
    assert type(tests) is tuple and len(tests) == 8
    shapes = tuple(validate(item) for item in tests)
    records = {item[0]: item for item in tests}
    assert len(records) == len({item[1] for item in tests}) == 8
    assert sum(len(shape) == 5 for shape in shapes) >= 2
    assert sum(shape[0][0] == 10**15 for shape in shapes) >= 2
    assert any((0, 0) in shape[1:] for shape in shapes)
    assert any(width >= 2 for shape in shapes for _, width in shape)
    verify_totals(records)
    print("All eight shapes and totals passed")
