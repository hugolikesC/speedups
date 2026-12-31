"""Check syntax as data. All numerical controls are written independently."""

from keyword import iskeyword
from math import comb
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


LIMIT = 10**15


def decimal(word):
    assert word.isdecimal() and (word == "0" or not word.startswith("0"))
    return int(word)


def expression_shape(body, names, params, used):
    # Read only the number of nodes, depth and degree of the expression.
    tokens = re.findall(r"[A-Za-z]+|[0-9]+|[()+*-]", body)
    assert "".join(tokens) == body
    cursor = 0

    def parse(level):
        nonlocal cursor
        if level == 2:
            word = tokens[cursor]
            cursor += 1
            if word == "(":
                stats = parse(0)
                assert tokens[cursor] == ")"
                cursor += 1
                return stats
            if word in names:
                return 1, 1, 1
            if word in params:
                assert abs(params[word]) <= 10**6
                used.add(word)
            else:
                if word == "-":
                    word = tokens[cursor]
                    cursor += 1
                assert decimal(word) <= 10**6
            return 1, 1, 0

        size, depth, degree = parse(level + 1)
        operations = ("+", "-") if level == 0 else ("*",)
        while cursor < len(tokens) and tokens[cursor] in operations:
            cursor += 1
            count, height, power = parse(level + 1)
            size += 1 + count
            depth = 1 + max(depth, height)
            degree = degree + power if level else max(degree, power)
        return size, depth, degree

    result = parse(0)
    assert cursor == len(tokens)
    return result


def validate(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for key, value in params.items():
        assert type(key) is str and key.isascii() and key.isalpha()
        assert not iskeyword(key) and key not in ("sum", "range")
        assert type(value) is int
    body, *loops = source[4:-1].split(" for ")
    assert 1 <= len(loops) <= 5
    names, used = set(), set()
    offsets = []
    features = set()
    for clause in loops:
        key, stop = clause.split(" in range(")
        assert len(key) == 1 and key.isalpha() and key not in names and key not in params
        assert stop.endswith(")")
        coeff = dict.fromkeys(names, 0)
        constant = None
        for term in stop[:-1].split("+"):
            if term in params or term.isdecimal():
                assert constant is None
                if term in params:
                    constant = params[term]
                    used.add(term)
                else:
                    constant = decimal(term)
            else:
                factor, times, index = term.partition("*")
                if not times:
                    factor, index = "1", term
                assert index in names and 1 <= decimal(factor) <= 8
                if coeff[index]:
                    features.add("repeated")
                coeff[index] += int(factor)
                assert coeff[index] <= 8
        assert constant is not None and 0 <= constant <= LIMIT
        if names and constant == 0 and not any(coeff.values()):
            features.add("empty")
        if sum(v > 0 for v in coeff.values()) >= 2:
            features.add("mixed")
        names.add(key)
        offsets.append(constant)
    size, depth, degree = expression_shape(body, names, params, used)
    assert size <= 63 and depth <= 24 and degree + len(names) <= 10
    assert used == set(params)
    if body.startswith("-") or any(value < 0 for value in params.values()):
        features.add("signed")
    return len(loops), offsets[0], features


def extrapolate(f, n, degree):
    # Each nested sum with affine limits increases polynomial degree by
    # at most one. One extra sample checks the predicted zero difference.
    values = [f(i) for i in range(degree + 2)]
    total = 0
    for k in range(degree + 1):
        total += comb(n, k) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    return total


def skew(n):
    return sum((j - 4*i)**3 for i in range(n) for j in range(8*i))


def shortlist(n):
    return sum(m * (m-1) * (m-2) * (m-3) * (m-4)
               for i in range(n) for j in range(i) for k in range(j)
               for l in range(k) for m in range(l))


def replay(n):
    return sum(k + 1 for j in range(n) for k in range(j))


def packing():
    total = 0
    for a in range(4):
        for b in range(a + a):
            for c in range(a + b):
                for d in range(c + c):
                    count = d + a + c + b + c
                    squares = count * (count - 1) * (2 * count - 1) // 6
                    gaps = squares - d * count * (count - 1) + count * d * d
                    total += gaps * (a + b - c) - 4 * (b + b) * count
    return total


def check():
    fixtures = cases()
    assert type(fixtures) is tuple and len(fixtures) == 8 and fixtures == cases()
    controls = {
        "latency-skew": extrapolate(skew, LIMIT, 5),
        "shortlist": extrapolate(shortlist, LIMIT, 10),
        "empty-crew": 0,
        "packing": packing(),
        "preview-grid": sum((x-w)**2 + (y-2*h)**2 for w in range(7) for h in range(5)
                            for x in range(2*w) for y in range(4*h)),
        "ledger": sum(19*(i-j) - 14*k for i in range(11) for j in range(2*i)
                      for k in range(2*i + 3*j)),
        "calibration": sum((i-20)**9 - 11 for i in range(41)),
        "log-replay": extrapolate(replay, LIMIT-8, 3) + 3*extrapolate(replay, LIMIT, 3),
    }
    shapes = []
    coverage = set()
    sources = set()
    for record in fixtures:
        assert type(record) is tuple and len(record) == 4
        label, source, params, expected = record
        assert type(label) is str and re.fullmatch(r"[a-z]+(?:-[a-z]+)*", label)
        assert source not in sources and len(label) <= 16
        sources.add(source)
        count, outer, flags = validate(source, params)
        shapes.append((count, outer))
        coverage.update(flags)
        assert type(expected) is int and expected == controls.pop(label), label
    assert not controls
    assert coverage == {"empty", "mixed", "repeated", "signed"}
    assert sum(count == 5 for count, _ in shapes) >= 2
    assert sum(outer == LIMIT for _, outer in shapes) >= 2


if __name__ == "__main__":
    check()
