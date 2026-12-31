"""Independently reconstruct the large sums from small literal loops."""

from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import _examples, cases


def shape(expr, depth):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and len(expr) in (2, 3)
    assert type(expr[0]) is str
    if len(expr) == 2:
        assert expr[0] == "var" and type(expr[1]) is int and 0 <= expr[1] < depth
        return 1, 1, 1
    op, left, right = expr
    assert op in ("+", "-", "*")
    ln, lh, ld = shape(left, depth)
    rn, rh, rd = shape(right, depth)
    degree = ld + rd if op == "*" else max(ld, rd)
    return 1 + ln + rn, 1 + max(lh, rh), degree


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, bounds, expr, expected = case
    assert type(label) is str and 0 < len(label) <= 40
    assert label.isascii() and label.isprintable()
    assert type(expected) is int
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(x) is int for x in row)
        assert 0 <= row[0] <= 10**15 and all(0 <= v <= 8 for v in row[1:])
    size, height, degree = shape(expr, len(bounds))
    assert size <= 63 and height <= 24 and degree + len(bounds) <= 10
    return degree


def evaluate(expr, positions):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    op, a, b = expr
    x, y = evaluate(a, positions), evaluate(b, positions)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def simulate(bounds, expr):
    def visit(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(w*x for w, x in zip(row[1:], prefix))
        assert 0 <= stop <= 40
        total = 0
        for i in range(stop):
            total += visit(prefix + (i,))
        return total

    return visit(())


def extrapolate(values, n):
    # Newton's forward formula at consecutive integer nodes starting at zero.
    result = 0
    order = 0
    while values:
        result += comb(n, order) * values[0]
        values = [y - x for x, y in zip(values, values[1:])]
        order += 1
    return result


def main():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    assert len({case[0] for case in suite}) == 8
    assert len({(case[1], case[2]) for case in suite}) == 8
    huge = 0
    for index, case in enumerate(suite):
        degree = validate(case)
        label, bounds, expr, expected = case
        long_axes = [i for i, row in enumerate(bounds) if row[0] >= 10**12]
        if not long_axes:
            assert simulate(bounds, expr) == expected, label
            continue
        huge += 1
        axis, = long_axes
        # No later stop reads the long position. Varying its constant gives
        # a polynomial of degree at most degree+1, even for a shifted stop.
        assert all(row[axis+1] == 0 for row in bounds[axis+1:])
        samples = []
        for n in range(degree + 4):
            small = bounds[:axis] + ((n,) + bounds[axis][1:],) + bounds[axis+1:]
            value = simulate(small, expr)
            assert _examples(n)[index] == (label, small, expr, value), (label, n)
            samples.append(value)
        # Reserve two small values to check the extrapolation separately.
        fit = samples[:-2]
        for n in range(len(fit), len(samples)):
            assert extrapolate(fit, n) == samples[n], (label, n)
        assert extrapolate(fit, bounds[axis][0]) == expected, label
    assert huge >= 3
    print(f"Verified {len(suite)} cases including {huge} large bounds")


if __name__ == "__main__":
    main()
