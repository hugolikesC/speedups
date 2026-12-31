"""Independent sign partitions and power sums for the fixed controls."""

from math import comb, isqrt
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(expr, guards):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 1, 1, 0
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "if":
        assert len(expr) == 7 and type(expr[1]) is str
        assert expr[1] in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(x) is int and abs(x) <= 10**30 for x in expr[2:5])
        guards.append(expr[2:5])
    else:
        assert len(expr) == 3 and expr[0] in ("+", "-", "*")
    ln, ld, lp = shape(expr[-2], guards)
    rn, rd, rp = shape(expr[-1], guards)
    return 1 + ln + rn, 1 + max(ld, rd), lp + rp if expr[0] == "*" else max(lp, rp)


def partition(n, guards):
    cuts = {0, n}
    for a, b, c in guards:
        if a:
            disc = b * b - 4 * a * c
            if disc < 0:
                continue
            width = isqrt(disc)
            estimates = ((-b - width) // (2 * a), (-b + width) // (2 * a))
        elif b:
            estimates = (-c // b,)
        else:
            continue
        # Flooring the square root perturbs each real root by at most
        # half a unit. Isolate all possible neighboring integer ties.
        for pos in estimates:
            cuts.update(t for t in range(pos - 1, pos + 3) if 0 < t < n)
    return sorted(cuts)


def coefficients(expr, at):
    if type(expr) is int:
        return (expr,)
    if expr == "x":
        return (0, 1)
    op = expr[0]
    if op == "if":
        _, relation, a, b, c, yes, no = expr
        predicate = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}[relation]
        branch = yes if predicate((a * at + b) * at + c, 0) else no
        return coefficients(branch, at)
    left = coefficients(expr[1], at)
    right = coefficients(expr[2], at)
    if op == "*":
        product = [0] * (len(left) + len(right) - 1)
        for i, u in enumerate(left):
            for j, v in enumerate(right):
                product[i + j] += u * v
        return tuple(product)
    size = max(len(left), len(right))
    left += (0,) * (size - len(left))
    right += (0,) * (size - len(right))
    sign = 1 if op == "+" else -1
    return tuple(u + sign * v for u, v in zip(left, right))


def power_sums(n, degree):
    # Sum (x+1)^(k+1) - x^(k+1) over x below n and isolate sum x^k.
    totals = []
    for k in range(degree + 1):
        value = n**(k + 1) - sum(comb(k + 1, j) * s for j, s in enumerate(totals))
        s = value // (k + 1)
        assert s * (k + 1) == value
        totals.append(s)
    return totals


def verify(n, expr, guards, degree):
    cuts = partition(n, guards)
    result = 0
    for start, stop in zip(cuts, cuts[1:]):
        poly = coefficients(expr, start)
        assert poly == coefficients(expr, stop - 1)
        lower = power_sums(start, degree)
        upper = power_sums(stop, degree)
        result += sum(k * (upper[i] - lower[i]) for i, k in enumerate(poly))
    return result


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels = set()
    directions = set()
    count_long = count_tiny = multiple = 0
    for item in data:
        assert type(item) is tuple and len(item) == 4
        label, n, expr, expected = item
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 20 and label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        guards = []
        size, depth, degree = shape(expr, guards)
        assert size <= 95 and depth <= 24 and degree <= 8
        actual = verify(n, expr, guards, degree)
        assert actual == expected, (label, actual, expected)
        count_long += n >= 10**15 - 10
        count_tiny += n <= 1
        multiple += len(guards) >= 2
        for a, b, c in guards:
            if n < 3 or b * b >= 4 * a * c:
                continue
            # Signs of the first and last forward differences.
            directions.add((a > 0, a + b > 0, a * (2 * n - 3) + b > 0))
    assert count_long >= 3 and count_tiny and multiple
    for convex in (False, True):
        for rising in (False, True):
            assert (convex, rising, rising) in directions
        assert (convex, not convex, convex) in directions
    print("Eight exact answers checked across all six quadratic directions")


if __name__ == "__main__":
    main()
