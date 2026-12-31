"""Compare exact interval counts with direct pixels and predicate searches."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = spec_from_file_location("display_row", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a workload file")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def polynomial(node, x):
    return (node[2] * x + node[3]) * x + node[4]


def selected(node, x):
    value = polynomial(node, x)
    if node[1] == ">":
        return value > 0
    assert node[1] == "<="
    return value <= 0


def samples(node, x):
    while type(node) is tuple:
        node = node[5] if selected(node, x) else node[6]
    return node


def switches(node, n):
    # Find a minimum by comparing neighbors on the convex integer curve.
    lo, hi = 0, n - 1
    while lo < hi:
        m = (lo + hi) // 2
        if polynomial(node, m) <= polynomial(node, m + 1):
            hi = m
        else:
            lo = m + 1
    bottom = lo
    # On each side a threshold predicate can change at most once.
    for lo, hi in ((0, bottom), (bottom, n - 1)):
        initial = selected(node, lo)
        if selected(node, hi) == initial:
            continue
        while hi > lo + 1:
            m = (lo + hi) // 2
            if selected(node, m) == initial:
                lo = m
            else:
                hi = m
        assert selected(node, hi - 1) != selected(node, hi)
        yield hi


def independent(n, expr):
    if not n:
        return 0, False
    cuts = {0, n}
    node = expr
    while type(node) is tuple:
        assert node[0] == "if" and node[2] > 0 and type(node[5]) is int
        cuts.update(switches(node, n))
        node = node[6]
    total = 0
    clipped = False
    ordered = sorted(cuts)
    for first, end in zip(ordered, ordered[1:]):
        rate = samples(expr, first)
        assert rate == samples(expr, end - 1)
        total += rate * (end - first)
        if selected(expr, first) and selected(expr[6][6], first):
            clipped = True
    return total, clipped


def main(path):
    workload = load_workload(path)
    small = large = 0
    coverage = set()
    for seed in (-10**22, -7, *range(24), 10**30 + 1):
        for size in (*range(17), 33, 64, 101, 257):
            n, expr = workload.generate(seed, size)
            assert n == size
            direct = workload.direct(n, expr)
            got = solve(n, expr)
            assert type(got) is int and got == direct, (seed, n, got, direct)
            assert independent(n, expr)[0] == direct
            if 1 <= n <= 3:
                assert got == expr[6][5]
            if n in (4, 5):
                assert got == expr[6][5] + 2 * expr[6][6][5]
            small += 1
        for size in (10**7 + 1, 10**12, 10**15 - 2, 10**15 - 1, 10**15):
            n, expr = workload.generate(seed, size)
            assert n == size
            expected, clipped = independent(n, expr)
            got = solve(n, expr)
            assert type(got) is int and got == expected, (seed, n, got, expected)
            coverage.add((expr[6][3] < expr[3], clipped))
            large += 1
    assert len(coverage) == 4, coverage
    print(f"Passed {small} direct checks and {large} large checks covering both directions and clipping.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the path to workload.py")
    main(sys.argv[1])
