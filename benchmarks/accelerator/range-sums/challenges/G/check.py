"""Validate the shapes and recompute every total without the case formulas."""

import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stress


def measure(expr, d):
    """Return the number of nodes, depth including leaves and total degree."""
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
    nl, hl, dl = measure(left, d)
    nr, hr, dr = measure(right, d)
    return 1 + nl + nr, 1 + max(hl, hr), dl + dr if op == "*" else max(dl, dr)


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, bounds, expr, answer = case
    assert type(label) is str and label.isascii() and label.isprintable() and 1 <= len(label) <= 32
    assert type(bounds) is tuple and len(bounds) == 5
    for index, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == index + 1
        assert all(type(value) is int for value in row)
        assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
    nodes, depth, degree = measure(expr, len(bounds))
    assert nodes <= 63 and depth <= 24 and degree + len(bounds) <= 10
    assert type(answer) is int
    return degree


def evaluate(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    x = evaluate(expr[1], point)
    y = evaluate(expr[2], point)
    if expr[0] == "+":
        return x + y
    if expr[0] == "-":
        return x - y
    return x * y


def literal(bounds, expr):
    """Simulate five ordinary loops only on tiny shapes."""
    (a,), (b, bi), (c, ci, cj), (d, di, dj, dk), (e, ei, ej, ek, el) = bounds
    total = 0
    for i in range(a):
        for j in range(b + bi*i):
            for k in range(c + ci*i + cj*j):
                for l in range(d + di*i + dj*j + dk*k):
                    for m in range(e + ei*i + ej*j + ek*k + el*l):
                        total += evaluate(expr, (i, j, k, l, m))
    return total


def difference_check(bounds, expr, degree):
    # Summing over an affine stop raises total polynomial degree by at most
    # one. With r loops still inside this one, degree+r+1 samples suffice.
    # The sum over 0..stop-1 of binomial(x,k) is binomial(stop,k+1).
    def visit(prefix):
        index = len(prefix)
        if index == len(bounds):
            return evaluate(expr, prefix)
        base, *slopes = bounds[index]
        stop = base + sum(w*x for w, x in zip(slopes, prefix))
        width = degree + len(bounds) - index
        values = [visit(prefix + (i,)) for i in range(min(stop, width))]
        if stop <= width:
            return sum(values)
        total = 0
        for k in range(1, width + 1):
            total += comb(stop, k) * values[0]
            values = [y - x for x, y in zip(values, values[1:])]
        return total

    return visit(())


def main():
    cases = stress.cases()
    assert len(cases) == 8 and cases == stress.cases()
    assert len({c[0] for c in cases}) == len({c[1:3] for c in cases}) == 8
    scales = {
        "strict-tail": (stress._strict_tail, 12),
        "weak-gaps": (stress._weak_gaps, 8),
        "odd-growth": (stress._odd_growth, 3),
        "mirrored-fan": (stress._mirrored_fan, 2),
        "late-staircase": (stress._late_staircase, 6),
        "offset-fifth": (stress._offset_fifth, 3),
        "empty-tip": (stress._empty_tip, 4),
    }
    huge = set()
    for case in cases:
        degree = validate(case)
        label, bounds, expr, expected = case
        if label == "long-product":
            assert measure(expr, len(bounds)) == (63, 24, 5)
        if label == "mirrored-fan":
            # Check that the zero total hides opposite, nonzero terms.
            for point, value in (((1, 0, 0, 1, 0), 729), ((1, 0, 0, 1, 9), -729)):
                for index, row in enumerate(bounds):
                    assert point[index] < row[0] + sum(w*x for w, x in zip(row[1:], point))
                assert evaluate(expr, point) == value
        actual = difference_check(bounds, expr, degree)
        assert actual == expected, (label, actual, expected)
        if max(row[0] for row in bounds) < 10**12:
            assert literal(bounds, expr) == expected, label
            continue
        huge.add(label)
        family, size = scales[label]
        for n in (0, 1, size):
            small = family(n)
            validate(small)
            name, rows, rule, answer = small
            assert name == label and rule == expr
            assert rows == tuple((n,) + row[1:] if row[0] >= 10**12 else row for row in bounds)
            simulated = literal(rows, rule)
            assert simulated == answer, (name, n, simulated, answer)
    assert huge == set(scales)
    print("8 exact totals checked, including 7 huge families and 21 scaled simulations")


if __name__ == "__main__":
    main()
