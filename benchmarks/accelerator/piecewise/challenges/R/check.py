"""Check the cost trees by monotone searches and integer differences."""

from math import comb
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def collect_cuts(n, a, b, c, cuts):
    # Split just after the floor of the vertex. Each side is monotone.
    pivot = max(0, min(n, (-b) // (2*a) + 1)) if a else n
    cuts.add(pivot)
    for start, stop in ((0, pivot), (pivot, n)):
        if stop - start < 2:
            continue
        last = stop - 1
        first_value = (a*start + b)*start + c
        last_value = (a*last + b)*last + c
        direction = -1 if first_value > last_value else 1
        # In increasing order these are the first nonnegative and positive entries.
        for target in (0, 1):
            lo, hi = start, stop
            while lo < hi:
                mid = (lo + hi) // 2
                if direction * ((a*mid + b)*mid + c) < target:
                    lo = mid + 1
                else:
                    hi = mid
            cuts.add(lo)


def inspect(expr, n, cuts, relations):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "if":
        _, op, a, b, c, left, right = expr
        assert type(op) is str and op in REL
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        relations.add(op)
        collect_cuts(n, a, b, c, cuts)
    else:
        op, left, right = expr
        assert op in ARITH
    nl, hl, dl = inspect(left, n, cuts, relations)
    nr, hr, dr = inspect(right, n, cuts, relations)
    degree = dl + dr if expr[0] == "*" else max(dl, dr)
    return nl + nr + 1, max(hl, hr) + 1, degree


def literal(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, relation, a, b, c, yes, no = expr
        chosen = yes if REL[relation](a*x*x + b*x + c, 0) else no
        return literal(chosen, x)
    op, left, right = expr
    return ARITH[op](literal(left, x), literal(right, x))


def subtotal(expr, start, stop, degree):
    # Every selector is constant here. Sum its polynomial in the binomial basis.
    length = stop - start
    column = [literal(expr, start + i) for i in range(min(degree + 1, length))]
    total = endpoint = order = 0
    while column:
        total += comb(length, order + 1) * column[0]
        endpoint += comb(length - 1, order) * column[0]
        column = [b - a for a, b in zip(column, column[1:])]
        order += 1
    assert endpoint == literal(expr, stop - 1)
    return total


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(item) is tuple and len(item) == 4 for item in data)
    assert len({item[0] for item in data}) == 8
    assert any(n <= 1 for _, n, _, _ in data)
    assert sum(n >= 10**15 - 5 for _, n, _, _ in data) >= 3
    complete = 0
    for label, n, expr, answer in data:
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 20
        assert type(n) is type(answer) is int and 0 <= n <= 10**15
        cuts, relations = {0, n}, set()
        nodes, depth, degree = inspect(expr, n, cuts, relations)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        complete += relations == set(REL)
        boundaries = sorted(cuts)
        result = sum(subtotal(expr, a, b, degree)
                     for a, b in zip(boundaries, boundaries[1:]))
        assert result == answer, (label, result, answer)
    assert complete >= 2
    print("Verified eight legal trees and totals. Two include all six predicates.")


if __name__ == "__main__":
    main()
