"""Cross-check the drill against a literal tree interpreter and interval rules."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect_tree(node, guards):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7 and node[1] in ("==", "<=", "<")
        assert all(type(c) is int and abs(c) <= 10**30 for c in node[2:5])
        assert node[5] != node[6]
        guards.append(node[1:5])
    else:
        assert len(node) == 3 and node[0] == "*"
    dl, hl, nl = inspect_tree(node[-2], guards)
    dr, hr, nr = inspect_tree(node[-1], guards)
    degree = dl + dr if node[0] == "*" else max(dl, dr)
    return degree, 1 + max(hl, hr), 1 + nl + nr


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "*":
        return literal(node[1], x) * literal(node[2], x)
    _, op, a, b, c, yes, no = node
    value = a*x*x + b*x + c
    if op == "<":
        take = value < 0
    elif op == "<=":
        take = value <= 0
    else:
        assert op == "=="
        take = value == 0
    return literal(yes if take else no, x)


def validated(seed, n):
    sample = generate(seed, n)
    assert type(sample) is tuple and len(sample) == 2
    assert sample == generate(seed, n)
    size, expr = sample
    assert type(size) is int and size == n
    guards = []
    degree, depth, nodes = inspect_tree(expr, guards)
    assert degree <= 8 and depth <= 24 and nodes <= 95
    assert len(guards) == len(set(guards)) == 4
    assert sum(a != 0 for _, a, _, _ in guards) == 3
    return expr


def probe_large(seed):
    n = 10**15
    expr = validated(seed, n)
    cue = isqrt(expr[4])
    assert cue*cue == expr[4] and expr[3] == -2*cue
    _, weight, near = expr[6]
    outer = near[6]
    close = isqrt(expr[4] - near[4])
    wide = isqrt(expr[4] - outer[4])
    assert 3 <= close <= 8 and 8 <= wide-close <= 19
    assert 0 < cue-wide < cue+wide < n-1
    assert {weight[5], weight[6]} == {1, 2}
    points = {0, n-1}
    for edge in (cue-wide, cue-close, cue, cue+close, cue+wide):
        points.update((edge-1, edge, edge+1))
    for x in points:
        if x == cue:
            expected = 100
        else:
            if cue-close <= x <= cue+close:
                base = near[5]
            elif cue-wide < x < cue+wide:
                base = outer[5]
            else:
                base = outer[6]
            expected = base * (weight[5] if x < cue else weight[6])
        assert literal(expr, x) == expected, (seed, x)
    return len(points)


def main():
    checks = probes = 0
    for seed in range(-12, 12):
        for n in (0, 1, 2, 5, 9, 16, 28, 51, 87, 120):
            expr = validated(seed, n)
            result = direct(n, expr)
            assert type(result) is int
            assert result == sum(literal(expr, x) for x in range(n)), (seed, n)
            checks += 1
        probes += probe_large(seed)
    print(f"Passed {checks} small totals and {probes} large point checks.")


if __name__ == "__main__":
    main()
