"""Check schema, independent finite differences and literal reduced runs."""

from math import comb
from operator import add, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stress


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, bounds, expr, expected = case
    assert type(label) is str and 0 < len(label) <= 40
    assert label.isascii() and label.isprintable()
    assert type(expected) is int
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(v) is int for v in row)
        assert 0 <= row[0] <= 10**15 and all(0 <= v <= 8 for v in row[1:])

    def inspect(node):
        if type(node) is int:
            assert abs(node) <= 1000000
            return 1, 1, 0
        assert type(node) is tuple and len(node) in (2, 3)
        if node[0] == "var":
            assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < len(bounds)
            return 1, 1, 1
        op, left, right = node
        assert op in ("+", "-", "*")
        a, b, c = inspect(left)
        d, e, f = inspect(right)
        return a + d + 1, max(b, e) + 1, c + f if op == "*" else max(c, f)

    size, depth, degree = inspect(expr)
    assert size <= 63 and depth <= 24 and degree + len(bounds) <= 10
    return degree


def interpolate(bounds, expr, degree):
    # Each deeper sum raises the maximum total degree by one. At a fixed
    # prefix, sum the Newton series with the binomial summation identity.
    op = {"+": add, "-": sub, "*": mul}

    def value(node, p):
        if type(node) is int:
            return node
        if node[0] == "var":
            return p[node[1]]
        return op[node[0]](value(node[1], p), value(node[2], p))

    def walk(p):
        i = len(p)
        if i == len(bounds):
            return value(expr, p)
        stop = bounds[i][0] + sum(a*b for a, b in zip(bounds[i][1:], p))
        count = min(stop, degree + len(bounds) - i)
        samples = [walk(p + (index,)) for index in range(count)]
        total = 0
        for k in range(count):
            total += comb(stop, k + 1) * samples[0]
            samples = [b - a for a, b in zip(samples, samples[1:])]
        return total

    return walk(())


def literal(bounds, expr):
    positions = []
    remaining = 50000

    def evaluate(t):
        if type(t) is int:
            return t
        if t[0] == "var":
            return positions[t[1]]
        l = evaluate(t[1])
        r = evaluate(t[2])
        if t[0] == "+":
            return l + r
        if t[0] == "-":
            return l - r
        return l * r

    def recurse():
        nonlocal remaining
        if len(positions) == len(bounds):
            return evaluate(expr)
        stop, *weights = bounds[len(positions)]
        for i, coefficient in enumerate(weights):
            stop += coefficient * positions[i]
        remaining -= stop
        if remaining < 0:
            raise AssertionError("tiny simulation budget exceeded")
        answer = 0
        for j in range(stop):
            positions.append(j)
            answer += recurse()
            positions.pop()
        return answer

    return recurse()


def main():
    full = stress.cases()
    small = stress._build(1, 5, 3, 2, 2, 4)
    assert len(full) == len(small) == 8 and full == stress.cases()
    assert len({c[0] for c in full}) == len({c[1:3] for c in full}) == 8
    huge = 0
    for original, reduced in zip(full, small):
        degree = validate(original)
        name, bounds, expr, answer = original
        assert interpolate(bounds, expr, degree) == answer, name
        assert validate(reduced) == degree
        label, tiny, formula, expected = reduced
        assert label == name and formula == expr
        assert tuple(row[1:] for row in tiny) == tuple(row[1:] for row in bounds)
        assert literal(tiny, formula) == expected, name
        if any(row[0] >= 10**12 for row in bounds):
            huge += 1
            assert all(row[0] < 10 for row in tiny)
        else:
            assert reduced == original
    assert huge >= 3
    print("Verified eight cases including", huge, "large cases and all reduced runs.")


if __name__ == "__main__":
    main()
