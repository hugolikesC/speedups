"""Verify the stress cases by literal execution and polynomial interpolation."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inspect_expr(expr, dimensions):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int
        assert 0 <= expr[1] < dimensions
        return 1, 1, 1
    op, left, right = expr
    assert op in ("+", "-", "*")
    nl, hl, dl = inspect_expr(left, dimensions)
    nr, hr, dr = inspect_expr(right, dimensions)
    degree = dl + dr if op == "*" else max(dl, dr)
    return 1 + nl + nr, 1 + max(hl, hr), degree


def evaluate(expr, position):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return position[expr[1]]
    op, left, right = expr
    a = evaluate(left, position)
    b = evaluate(right, position)
    if op == "*":
        return a * b
    if op == "+":
        return a + b
    return a - b


def literal(bounds, expr):
    def visit(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        base, *weights = bounds[len(prefix)]
        stop = base + sum(w * i for w, i in zip(weights, prefix))
        assert 0 <= stop <= 100
        total = 0
        for index in range(stop):
            total += visit(prefix + (index,))
        return total

    return visit(())


def interpolate(values, n):
    # Newton series with coefficients taken from the first differences.
    answer = 0
    binomial = 1
    for order in range(len(values)):
        answer += binomial * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
        binomial = binomial * (n - order) // (order + 1)
    return answer


def check():
    suite = cases()
    assert len(suite) == 8 and cases() == suite
    assert len({label for label, _, _, _ in suite}) == 8
    assert len({(bounds, expr) for _, bounds, expr, _ in suite}) == 8
    degrees = []
    huge = 0
    for label, bounds, expr, expected in suite:
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and type(expected) is int
        assert type(bounds) is tuple and 1 <= len(bounds) <= 5
        for i, row in enumerate(bounds):
            assert type(row) is tuple and len(row) == i + 1
            assert all(type(value) is int for value in row)
            assert 0 <= row[0] <= 10**15
            assert all(0 <= weight <= 8 for weight in row[1:])
        nodes, depth, degree = inspect_expr(expr, len(bounds))
        degrees.append(degree)
        assert nodes <= 63 and depth <= 24 and degree + len(bounds) <= 10

        n = bounds[0][0]
        if n < 10**12:
            assert literal(bounds, expr) == expected, label
            continue
        huge += 1
        # Keep all inner stops and expression coefficients unchanged.
        # Summing each polynomial over an affine range adds at most
        # one degree, so degree+d+1 samples determine the whole sum.
        count = degree + len(bounds) + 1
        values = [literal(((k,),) + bounds[1:], expr) for k in range(count)]
        holdout = count + 1
        assert interpolate(values, holdout) == literal(((holdout,),) + bounds[1:], expr), label
        assert interpolate(values, n) == expected, label
    assert huge == 6
    assert degrees == [9, 9, 8, 8, 5, 5, 5, 5]


if __name__ == "__main__":
    check()
