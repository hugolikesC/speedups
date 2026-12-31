"""Check the schema and reconstruct each answer from literal small runs."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(expr, dimensions):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 0
    assert type(expr) is tuple and expr and type(expr[0]) is str
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int
        assert 0 <= expr[1] < dimensions
        return 1, 1, 1
    assert len(expr) == 3 and expr[0] in ("+", "-", "*")
    nl, hl, dl = shape(expr[1], dimensions)
    nr, hr, dr = shape(expr[2], dimensions)
    degree = dl + dr if expr[0] == "*" else max(dl, dr)
    return nl + nr + 1, max(hl, hr) + 1, degree


def evaluate(expr, positions):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    a = evaluate(expr[1], positions)
    b = evaluate(expr[2], positions)
    if expr[0] == "+":
        return a + b
    if expr[0] == "-":
        return a - b
    return a * b


def literal(bounds, expr, prefix=()):
    if len(prefix) == len(bounds):
        return evaluate(expr, prefix)
    row = bounds[len(prefix)]
    stop = row[0] + sum(c * p for c, p in zip(row[1:], prefix))
    assert 0 <= stop <= 128  # Only small models reach this routine.
    total = 0
    for pos in range(stop):
        total += literal(bounds, expr, prefix + (pos,))
    return total


def extrapolate(bounds, expr, scale, degree):
    # Replacing every occurrence of the large constant by t keeps all
    # stops nonnegative. A discrete sum raises total degree by at most
    # one, and substituting an affine stop cannot raise it further.
    limit = degree + len(bounds)
    values = []
    for t in range(limit + 3):
        small = tuple((t,) + row[1:] if row[0] == scale else row
                      for row in bounds)
        values.append(literal(small, expr))

    # Newton's forward formula. Two extra samples check the degree bound.
    answer = 0
    choose = 1
    for order in range(limit + 1):
        answer += choose * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
        choose = choose * (scale - order) // (order + 1)
    assert values == [0, 0]
    return answer


def main():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    labels = set()
    inputs = set()
    huge = 0
    for case in suite:
        assert type(case) is tuple and len(case) == 4
        label, bounds, expr, expected = case
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert type(expected) is int
        assert type(bounds) is tuple and 1 <= len(bounds) <= 5
        for i, row in enumerate(bounds):
            assert type(row) is tuple and len(row) == i + 1
            assert type(row[0]) is int and 0 <= row[0] <= 10**15
            assert all(type(c) is int and 0 <= c <= 8 for c in row[1:])
        nodes, height, degree = shape(expr, len(bounds))
        assert nodes <= 63 and height <= 24 and degree + len(bounds) <= 10
        assert (bounds, expr) not in inputs
        inputs.add((bounds, expr))
        scales = {row[0] for row in bounds if row[0] >= 10**12}
        if scales:
            assert len(scales) == 1
            huge += 1
            actual = extrapolate(bounds, expr, scales.pop(), degree)
        else:
            actual = literal(bounds, expr)
        assert actual == expected, (label, actual, expected)
    assert huge >= 3
    print(f"Checked {len(suite)} distinct cases including {huge} large cases.")


if __name__ == "__main__":
    main()
