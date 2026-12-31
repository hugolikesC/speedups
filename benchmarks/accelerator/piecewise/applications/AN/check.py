"""Check the backdrop expression and compare it with exact tile counts."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect_tree(node, rules, depth=1):
    assert depth <= 24
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert type(op) is str and op in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert left != right
        rules.add(node)
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    nl, dl = inspect_tree(left, rules, depth + 1)
    nr, dr = inspect_tree(right, rules, depth + 1)
    return nl + nr + 1, (dl + dr if node[0] == "*" else max(dl, dr))


def checked(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    count, expr = result
    assert type(count) is int and count == n and 0 <= count <= 10**15
    rules = set()
    size, degree = inspect_tree(expr, rules)
    assert size <= 95 and degree <= 8
    assert 2 <= len(rules) <= 6 and any(rule[2] for rule in rules)
    assert result == generate(seed, n)
    return expr


def point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        q = (a * x + b) * x + c
        passes = {"<": q < 0, "<=": q <= 0, "==": q == 0,
                  "!=": q != 0, ">=": q >= 0, ">": q > 0}
        return point(yes if passes[op] else no, x)
    op, left, right = node
    u, v = point(left, x), point(right, x)
    if op == "+":
        return u + v
    if op == "-":
        return u - v
    assert op == "*"
    return u * v


def small_cases():
    equality = False
    cases = 0
    for seed in range(20):
        for n in range(16):
            expr = checked(seed, n)
            costs = tuple(point(expr, x) for x in range(n))
            result = direct(n, expr)
            assert type(result) is int and result == sum(costs), (seed, n)
            assert expr == generate(seed, n)[1]
            # If the active tiles exactly fill one controller, only one runs.
            area, drive = expr[1][1], expr[2]
            capacity = (point(area, 0) + 1) // 2
            for x in range(n):
                if point(area, x) == capacity:
                    equality = True
                    assert point(drive, x) == drive[6]
            cases += 1
    assert equality
    return cases


def large_case(seed, n):
    expr = checked(seed, n)
    _, (_, area, power), drive = expr
    # At the last cue a single row remains. Recover the extra width
    # independently of the coefficients used by the production loop.
    extra = point(area, n - 1) - 1
    assert 2 <= extra <= 10
    full = n * (n + extra)
    capacity = (full + 1) // 2
    # Largest height h satisfying h*(h+extra) <= capacity.
    last_height = (isqrt(extra * extra + 4 * capacity) - extra) // 2
    change = n - last_height
    fade = power[4]
    assert fade in {n - (part * n + 9) // 10 for part in (2, 3, 4)}
    assert 0 < change < fade < n
    bright, dim = point(power, 0), point(power, n - 1)
    single = point(drive, n - 1)
    assert bright > dim > 0 and single > 0
    samples = (0, 1, change - 1, change, change + 1, n // 2,
               fade - 1, fade, fade + 1, n - 2, n - 1)
    for x in samples:
        height = n - x
        tiles = height * (height + extra)
        rate = bright if x < fade else dim
        controllers = 1 if tiles <= capacity else 2
        assert point(area, x) == tiles
        assert point(power, x) == rate
        assert point(drive, x) == controllers * single
        assert point(expr, x) == tiles * rate + controllers * single
    # The same expression can be replayed for just its first three cues.
    assert direct(3, expr) == sum(point(expr, x) for x in range(3))


if __name__ == "__main__":
    count = small_cases()
    assert generate(0, 12) != generate(1, 12)
    for height in (10**6, 10**6 + 1, 10**12 + 93, 10**15 - 1, 10**15):
        for seed in (-8, 0, 3, 501):
            large_case(seed, height)
    print(count, "small totals and 20 sampled large layouts passed")
