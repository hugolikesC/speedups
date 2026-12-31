"""Independent checks using literal range loops and finite differences."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def _shape(expr, dimensions):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and len(expr) in (2, 3)
    assert type(expr[0]) is str
    if len(expr) == 2:
        assert expr[0] == "var"
        assert type(expr[1]) is int and 0 <= expr[1] < dimensions
        return 1, 1, 1
    op, left, right = expr
    assert op in ("+", "-", "*")
    nl, hl, dl = _shape(left, dimensions)
    nr, hr, dr = _shape(right, dimensions)
    return 1 + nl + nr, 1 + max(hl, hr), dl + dr if op == "*" else max(dl, dr)


def _literal(bounds, expr):
    prefix = []

    def value(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return prefix[node[1]]
        left = value(node[1])
        right = value(node[2])
        if node[0] == "+":
            return left + right
        if node[0] == "-":
            return left - right
        return left * right

    def loop():
        if len(prefix) == len(bounds):
            return value(expr)
        row = bounds[len(prefix)]
        stop = row[0] + sum(row[k + 1] * p for k, p in enumerate(prefix))
        subtotal = 0
        for i in range(stop):
            prefix.append(i)
            subtotal += loop()
            prefix.pop()
        return subtotal

    return loop()


def _extrapolate(samples, target):
    # The k-th forward difference at zero multiplies C(target, k).
    result = 0
    weight = 1
    for k in range(len(samples)):
        result += weight * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
        weight = weight * (target - k) // (k + 1)
    return result


def _verify_total(bounds, expr, expected, degree):
    large = [row[0] for row in bounds if row[0] >= 10**12]
    if not large:
        assert _literal(bounds, expr) == expected
        return False

    # Vary all large intercepts together, keeping their differences fixed.
    # Summing a polynomial up to an affine stop raises degree by at most one.
    target = min(large)
    samples = []
    limit = degree + len(bounds)
    for scale in range(limit + 2):
        small = tuple(
            (row[0] - target + scale,) + row[1:] if row[0] >= 10**12 else row
            for row in bounds
        )
        samples.append(_literal(small, expr))
    # Reserve a direct simulation beyond the interpolation points.
    assert _extrapolate(samples[:-1], limit + 1) == samples[-1]
    assert _extrapolate(samples[:-1], target) == expected
    return True


def check():
    batch = cases()
    assert len(batch) == 8 and batch == cases()
    labels = set()
    problems = set()
    huge = 0
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, bounds, expr, answer = case
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert type(bounds) is tuple and 1 <= len(bounds) <= 5
        for i, row in enumerate(bounds):
            assert type(row) is tuple and len(row) == i + 1
            assert all(type(x) is int for x in row)
            assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
        nodes, height, degree = _shape(expr, len(bounds))
        assert nodes <= 63 and height <= 24 and degree + len(bounds) <= 10
        assert type(answer) is int and (bounds, expr) not in problems
        problems.add((bounds, expr))
        huge += _verify_total(bounds, expr, answer, degree)
    assert huge >= 3


if __name__ == "__main__":
    check()
