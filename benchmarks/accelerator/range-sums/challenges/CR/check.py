"""Independent validation from small literal runs and exact interpolation."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(expr, dimensions):
    """Return node count, depth and total degree."""
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and expr and type(expr[0]) is str
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < dimensions
        return 1, 1, 1
    assert len(expr) == 3 and expr[0] in ("+", "-", "*")
    nl, hl, dl = shape(expr[1], dimensions)
    nr, hr, dr = shape(expr[2], dimensions)
    degree = dl + dr if expr[0] == "*" else max(dl, dr)
    return 1 + nl + nr, 1 + max(hl, hr), degree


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


def literal(bounds, expr):
    positions = [0] * len(bounds)

    def visit(i):
        if i == len(bounds):
            return evaluate(expr, positions)
        row = bounds[i]
        stop = row[0]
        for j in range(i):
            stop += row[j + 1] * positions[j]
        total = 0
        for index in range(stop):
            positions[i] = index
            total += visit(i + 1)
        return total

    return visit(0)


def interpolate(samples, target):
    # Lagrange basis at an integer on consecutive nodes is integral.
    # Check each division exactly, including negative denominators.
    result = 0
    for i, value in enumerate(samples):
        numerator, denominator = value, 1
        for j in range(len(samples)):
            if i != j:
                numerator *= target - j
                denominator *= i - j
        contribution = numerator // denominator
        assert contribution * denominator == numerator
        result += contribution
    return result


def main():
    records = cases()
    assert len(records) == 8
    labels, queries = set(), set()
    huge = 0
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, bounds, expr, expected = record
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert type(bounds) is tuple and 1 <= len(bounds) <= 5
        for i, row in enumerate(bounds):
            assert type(row) is tuple and len(row) == i + 1
            assert all(type(x) is int for x in row)
            assert 0 <= row[0] <= 10**15
            assert all(0 <= slope <= 8 for slope in row[1:])
        assert any(slope > 1 for row in bounds for slope in row[1:])
        nodes, depth, degree = shape(expr, len(bounds))
        limit = degree + len(bounds)
        assert nodes <= 63 and depth <= 24 and limit <= 10
        assert (bounds, expr) not in queries
        queries.add((bounds, expr))
        assert type(expected) is int

        # Every large constant in one query stands for the same scale.
        # Each sum to an affine stop raises total degree by at most one.
        # The small direct runs therefore determine the entire polynomial.
        scale = max(row[0] for row in bounds)
        huge += scale >= 10**12
        assert all(row[0] == scale or row[0] <= 3 for row in bounds)
        samples = []
        for t in range(limit + 1):
            scaled = tuple((t,) + row[1:] if row[0] == scale else row for row in bounds)
            samples.append(literal(scaled, expr))
        actual = interpolate(samples, scale)
        assert actual == expected, (label, actual, expected)
    assert huge >= 3


if __name__ == "__main__":
    main()
