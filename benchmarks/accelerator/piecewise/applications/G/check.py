"""Check the expression contract and compare with a literal interpreter."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}
COMPARE = {
    "<": operator.lt, "<=": operator.le, "==": operator.eq,
    "!=": operator.ne, ">=": operator.ge, ">": operator.gt,
}


def cost(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, relation, a, b, c, yes, no = tree
        take = COMPARE[relation](a * x * x + b * x + c, 0)
        return cost(yes if take else no, x)
    op, left, right = tree
    return ARITHMETIC[op](cost(left, x), cost(right, x))


def inspect(tree, guards):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "if":
        _, relation, a, b, c, left, right = tree
        assert type(relation) is str and relation in COMPARE
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert left != right
        guards.add(tree)
    else:
        op, left, right = tree
        assert op in ARITHMETIC
    ln, lh, ld = inspect(left, guards)
    rn, rh, rd = inspect(right, guards)
    return ln + rn + 1, max(lh, rh) + 1, ld + rd if tree[0] == "*" else max(ld, rd)


def checked(seed, n):
    pair = generate(seed, n)
    assert type(pair) is tuple and pair == generate(seed, n)
    size, expr = pair
    assert type(size) is int and size == n
    guards = set()
    nodes, depth, degree = inspect(expr, guards)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert len(guards) == 3 and any(g[2] for g in guards)
    assert expr[0] == "+" and expr[2][0] == "*"
    chamber, shelves, rate = expr[1], expr[2][1], expr[2][2]
    assert chamber[:5] == ("if", "==", 0, 1, 0)
    assert shelves[:4] == ("if", ">=", -4, 4 * max(1, n - 1))
    assert rate[:4] == ("if", "<", 0, 1)
    assert all(g[5] > g[6] > 0 for g in guards)
    change = -rate[4]
    assert any(10 * (change - 1) < t * n <= 10 * change for t in range(3, 8))
    return expr


def large(seed, n):
    expr = checked(seed, n)
    chamber, shelves, rate = expr[1], expr[2][1], expr[2][2]
    span = n - 1
    threshold = -shelves[4]
    # Recover the unique target fraction from the rounded threshold.
    targets = [t for t in (7, 9, 12, 15)
               if 16 * (threshold - 1) < t * span * span <= 16 * threshold]
    assert len(targets) == 1
    target = targets[0]

    def busy(x):
        return 64 * x * (span - x) >= target * span * span

    # Bisect only the rising half of the unrounded envelope.
    low, high = 0, span // 2
    assert not busy(low) and busy(high)
    while high - low > 1:
        mid = (low + high) // 2
        if busy(mid):
            high = mid
        else:
            low = mid
    start, last, change = high, span - high, -rate[4]
    assert 0 < start < last < span and 0 < change < span
    assert busy(start) and not busy(start - 1)
    assert busy(last) and not busy(last + 1)

    sample = {0, 1, span // 2, span - 1, span}
    for boundary in (start, last, change):
        sample.update((boundary - 1, boundary, boundary + 1))
    for x in sample:
        base = chamber[5] if x == 0 else chamber[6]
        count = shelves[5] if busy(x) else shelves[6]
        wh = rate[6] if x >= change else rate[5]
        assert cost(expr, x) == base + count * wh, (seed, n, x)


def check():
    examples = set()
    for seed in (-17, 0, 1, 2, 3, 4, 5, 6, 7, 8):
        for n in range(25):
            expr = checked(seed, n)
            actual = direct(n, expr)
            assert type(actual) is int
            assert actual == sum(cost(expr, x) for x in range(n)), (seed, n)
            if n == 24:
                examples.add(expr)
        large(seed, 10**15)
        large(seed, 10**15 - 7)
    assert len(examples) > 1


if __name__ == "__main__":
    check()
