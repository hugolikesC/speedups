"""Independent checks by literal small loops and exact interpolation."""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def expression_size(expr, dimensions):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and len(expr) in (2, 3)
    op = expr[0]
    assert type(op) is str
    if op == "var":
        assert len(expr) == 2 and type(expr[1]) is int
        assert 0 <= expr[1] < dimensions
        return 1, 1, 1
    assert op in ("+", "-", "*") and len(expr) == 3
    ln, lh, ld = expression_size(expr[1], dimensions)
    rn, rh, rd = expression_size(expr[2], dimensions)
    degree = ld + rd if op == "*" else max(ld, rd)
    return ln + rn + 1, max(lh, rh) + 1, degree


def evaluate(expr, positions):
    if type(expr) is int:
        return expr
    op = expr[0]
    if op == "var":
        return positions[expr[1]]
    u = evaluate(expr[1], positions)
    v = evaluate(expr[2], positions)
    if op == "+":
        return u + v
    if op == "-":
        return u - v
    return u * v


def small_total(bounds, expr):
    assert all(row[0] <= 11 for row in bounds)

    def visit(prefix):
        i = len(prefix)
        if i == len(bounds):
            return evaluate(expr, prefix)
        base, *slopes = bounds[i]
        stop = base
        for weight, index in zip(slopes, prefix):
            stop += weight * index
        total = 0
        for j in range(stop):
            total += visit(prefix + (j,))
        return total

    return visit(())


def interpolate(samples, target):
    # The nodes are consecutive integers. Each Lagrange basis value here
    # is integral, and exact division is checked before adding it.
    total = 0
    for i, sample in enumerate(samples):
        numerator = denominator = 1
        for j in range(len(samples)):
            if j != i:
                numerator *= target - j
                denominator *= i - j
        basis = numerator // denominator
        assert basis * denominator == numerator
        total += sample * basis
    return total


def check():
    records = cases()
    assert type(records) is tuple and len(records) == 8
    assert records == cases()
    labels, inputs = set(), set()
    huge = 0
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, bounds, expr, expected = record
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable()
        assert label not in labels
        labels.add(label)
        assert type(expected) is int
        assert type(bounds) is tuple and 1 <= len(bounds) <= 5
        for i, row in enumerate(bounds):
            assert type(row) is tuple and len(row) == i + 1
            assert all(type(x) is int for x in row)
            assert 0 <= row[0] <= 10**15
            assert all(0 <= slope <= 8 for slope in row[1:])
        nodes, depth, degree = expression_size(expr, len(bounds))
        limit = degree + len(bounds)
        assert nodes <= 63 and depth <= 24 and limit <= 10
        assert (bounds, expr) not in inputs
        inputs.add((bounds, expr))

        large = [i for i, row in enumerate(bounds) if row[0] >= 10**12]
        if not large:
            assert small_total(bounds, expr) == expected, label
            continue
        huge += 1
        assert len(large) == 1
        axis = large[0]
        target = bounds[axis][0]

        # A sum of powers raises total degree by at most one. Substituting
        # an affine stop cannot raise it further. After all loops, at most
        # degree + dimensions powers of the scaled constant remain.
        def scaled(size):
            row = (size,) + bounds[axis][1:]
            shape = bounds[:axis] + (row,) + bounds[axis + 1:]
            return small_total(shape, expr)

        samples = [scaled(i) for i in range(limit + 1)]
        assert interpolate(samples, limit + 1) == scaled(limit + 1), label
        assert interpolate(samples, target) == expected, label
    assert huge >= 3
    print("Verified", len(records), "cases including", huge, "large instances")


if __name__ == "__main__":
    check()
