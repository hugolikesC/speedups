"""Check the supplied batch loop and independently locate large price changes."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(filename):
    spec = spec_from_file_location("warranty_workload", filename)
    if spec is None or spec.loader is None:
        raise ValueError("expected a workload.py path")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        value = (a * x + b) * x + c
        if op == "<":
            passed = value < 0
        elif op == "<=":
            passed = value <= 0
        else:
            assert op == ">="
            passed = value >= 0
        return point(yes if passed else no, x)
    op, left, right = node
    u, v = point(left, x), point(right, x)
    if op == "+":
        return u + v
    assert op == "*"
    return u * v


def cross(expr, lo, hi, limit):
    """Find the first batch across a single cost threshold in a bracket."""
    below = point(expr, lo) <= limit
    assert (point(expr, hi) <= limit) != below
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if (point(expr, mid) <= limit) == below:
            lo = mid
        else:
            hi = mid
    return hi


def large_total(n, expr):
    # Halfway through a long run, both possible lot prices exceed the
    # normal plateau. The final batch has returned to that plateau.
    middle = n // 2
    normal = point(expr, n - 1)
    assert point(expr, 0) < normal < point(expr, middle)
    first = cross(expr, 0, middle, normal)
    stop = cross(expr, middle, n - 1, normal)
    gross = point(expr, first)
    credit_start = cross(expr, first, stop, gross - 1)
    reduced = point(expr, credit_start)
    ramp = cross(expr, 0, first, normal - 1)
    assert 4 <= ramp <= 12 and ramp < first < credit_start < stop
    assert point(expr, ramp) == point(expr, first - 1) == point(expr, stop) == normal
    assert point(expr, credit_start - 1) == gross
    assert normal < reduced == point(expr, stop - 1) < gross
    assert stop - credit_start == (stop - first) // 2
    # Sum the short ramp literally and the three observed price levels
    # by how many batches they occupy. No root formula is used here.
    return (sum(point(expr, x) for x in range(ramp))
            + (first - ramp + n - stop) * normal
            + (credit_start - first) * gross
            + (stop - credit_start) * reduced)


def main(filename):
    workload = load_workload(filename)
    small = large = 0
    seen = set()
    for seed in (-31, 0, 1, 2, 23, 117, 184, 10**33):
        for n in range(77):
            count, expr = workload.generate(seed, n)
            got = solve(count, expr)
            want = workload.direct(count, expr)
            assert type(got) is int and got == want, (seed, n, got, want)
            assert got == sum(point(expr, x) for x in range(n))
            small += 1
            if not n:
                continue
            _, volume, rate = expr
            ramp = -volume[4]
            lot = tuple(i for i in range(n) if point(rate, i) > rate[6])
            if len(lot) == 1:
                seen.add("singleton")
            if lot[0] == ramp:
                seen.add("first")
            if lot[-1] == ramp:
                seen.add("last")
            if -rate[5][2][4] == ramp:
                seen.add("credit")
        for n in (10**6 + 7, 10**12 + 1, 10**15 - 1, 10**15):
            count, expr = workload.generate(seed, n)
            got = solve(count, expr)
            want = large_total(count, expr)
            assert type(got) is int and got == want, (seed, n, got, want)
            large += 1
    assert seen == {"singleton", "first", "last", "credit"}
    print(small, "direct comparisons and", large, "large cost checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    main(sys.argv[1])
