"""Check closed forms against literal loops and exact finite differences."""

import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dimensions(expr, d):
    """Return expression size, levels and syntactic degree."""
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and len(expr) in (2, 3)
    assert type(expr[0]) is str
    if len(expr) == 2:
        assert expr[0] == "var" and type(expr[1]) is int and 0 <= expr[1] < d
        return 1, 1, 1
    op, left, right = expr
    assert op in ("+", "-", "*")
    nl, hl, dl = dimensions(left, d)
    nr, hr, dr = dimensions(right, d)
    degree = dl + dr if op == "*" else max(dl, dr)
    return nl + nr + 1, 1 + max(hl, hr), degree


def validate(bounds, expr):
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(value) is int for value in row)
        assert 0 <= row[0] <= 10**15
        assert all(0 <= value <= 8 for value in row[1:])
    nodes, levels, degree = dimensions(expr, len(bounds))
    assert nodes <= 63 and levels <= 24 and degree + len(bounds) <= 10
    return degree + len(bounds)


def evaluate(expr, positions):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    left = evaluate(expr[1], positions)
    right = evaluate(expr[2], positions)
    if expr[0] == "+":
        return left + right
    if expr[0] == "-":
        return left - right
    return left * right


def simulate(bounds, expr):
    positions = [0] * len(bounds)
    visits = 0
    charge = None

    def loop(i):
        nonlocal visits, charge
        if i == len(bounds):
            value = evaluate(expr, positions)
            if visits == 0:
                charge = value
            assert value == charge
            visits += 1
            return value
        row = bounds[i]
        stop = row[0] + sum(row[j + 1] * positions[j] for j in range(i))
        assert 0 <= stop < 100  # Only small simulations belong here.
        total = 0
        for value in range(stop):
            positions[i] = value
            total += loop(i + 1)
        return total

    result = loop(0)
    return result, visits


def extrapolate(bounds, expr, degree, base):
    # Replace all large constants by a common scale plus their original
    # offsets. Summing a polynomial to an affine stop adds at most one
    # degree. All stops are nonnegative at every simulated scale.
    samples = []
    for scale in range(degree + 2):
        small = tuple(
            (row[0] - base + scale,) + row[1:] if row[0] >= base else row
            for row in bounds
        )
        value, _ = simulate(small, expr)
        samples.append(value)

    # Newton's forward formula. One extra sample checks the degree bound.
    result = 0
    for order in range(degree + 1):
        result += comb(base, order) * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
    assert samples == [0]
    return result


def main():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8
    assert entries == cases()
    labels = set()
    inputs = set()
    huge = 0
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 4
        label, bounds, expr, expected = entry
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        assert type(expected) is int
        degree = validate(bounds, expr)
        assert (bounds, expr) not in inputs
        labels.add(label)
        inputs.add((bounds, expr))
        large = [row[0] for row in bounds if row[0] >= 10**12]
        if large:
            huge += 1
            actual = extrapolate(bounds, expr, degree, min(large))
        else:
            actual, visits = simulate(bounds, expr)
            assert visits > 0
        assert actual == expected, label
    assert huge >= 3
    print(f"Checked {len(entries)} distinct cases including {huge} large domains.")


if __name__ == "__main__":
    main()
