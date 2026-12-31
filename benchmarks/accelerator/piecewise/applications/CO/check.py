"""Check the expression, the literal loop and the ride reserve model."""

import operator
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}
COMPARE = {
    "<": operator.lt, "<=": operator.le, "==": operator.eq,
    "!=": operator.ne, ">=": operator.ge, ">": operator.gt,
}


def shape(node, guards, depth=1):
    assert depth <= 24
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1
    assert type(node) is tuple and type(node[0]) is str
    op = node[0]
    if op == "if":
        _, relation, a, b, c, left, right = node
        assert type(relation) is str and relation in COMPARE
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert left != right
        guards.append(node[:5])
    else:
        assert op in ARITH
        _, left, right = node
    nl, dl = shape(left, guards, depth + 1)
    nr, dr = shape(right, guards, depth + 1)
    return 1 + nl + nr, dl + dr if op == "*" else max(dl, dr)


def make_case(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and args == generate(seed, n)
    size, expr = args
    assert type(size) is int and size == n
    guards = []
    count, degree = shape(expr, guards)
    assert count <= 95 and degree <= 8
    assert len(set(guards)) == len(guards) == 4
    assert sum(g[2] != 0 for g in guards) == 3
    return expr, guards


def holds(guard, x):
    _, relation, a, b, c = guard
    return COMPARE[relation](a * x**2 + b * x + c, 0)


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        return literal(node[5] if holds(node[:5], x) else node[6], x)
    op, left, right = node
    return ARITH[op](literal(left, x), literal(right, x))


def reserve_model(seed, n):
    # Compare percentages by cross multiplication, with no rounded cutoffs.
    draw = Random(seed).randint
    regular, peak, loaded, end = draw(25, 40), draw(78, 90), draw(53, 68), draw(23, 46)
    quiet, extra, surge = draw(30, 50), draw(20, 35), draw(25, 45)
    base, surcharge, credit = draw(8, 16), draw(3, 8), draw(2, 6)
    span = max(1, n - 1)
    square = span**2

    def cost(day):
        demand = 100 * (square - (2 * day - span)**2)
        runs = quiet
        if demand >= regular * square:
            runs += extra
        if demand > peak * square:
            runs += surge
        rate = base
        if demand > loaded * square:
            rate += surcharge
        if 100 * day < end * n:
            rate -= credit
        return runs * rate

    return cost, (regular, peak, loaded)


def check_small():
    ties = set()
    sizes = (0, 1, 2, 3, 4, 5, 6, 9, 11, 16, 21, 31, 48, 101)
    for seed in range(64):
        for n in sizes:
            expr, _ = make_case(seed, n)
            model, thresholds = reserve_model(seed, n)
            costs = [literal(expr, x) for x in range(n)]
            assert costs == [model(x) for x in range(n)], (seed, n)
            result = direct(n, expr)
            assert type(result) is int and result == sum(costs), (seed, n)
            if n == 11:
                # Days 1, 2 and 3 reach exactly 36, 64 and 84 percent.
                ties.update(i for i, p in enumerate(thresholds) if p in (36, 64, 84))
    assert ties == {0, 1, 2}
    assert generate(0, 101) != generate(1, 101)


def check_large():
    n = 10**15
    last = n - 1
    for seed in (-9, 0, 1, 2, 10**20):
        expr, guards = make_case(seed, n)
        model, _ = reserve_model(seed, n)
        samples = {0, 1, last // 2, n // 2, last - 1, last}
        for guard in guards:
            if guard[2] == 0:
                end = -guard[4]
                assert 0 < end < last
                assert holds(guard, end - 1) and not holds(guard, end)
                samples.update((end - 1, end, end + 1))
                continue
            lo, hi = 0, last // 2
            assert not holds(guard, lo) and holds(guard, hi)
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if holds(guard, mid):
                    hi = mid
                else:
                    lo = mid
            assert holds(guard, last - hi) and not holds(guard, last - lo)
            for day in (lo, hi, hi + 1):
                samples.update((day, last - day))
        for day in samples:
            assert literal(expr, day) == model(day), (seed, day)


if __name__ == "__main__":
    check_small()
    check_large()
