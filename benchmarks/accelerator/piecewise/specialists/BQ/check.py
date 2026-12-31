"""Compare the band formula with direct replay and independently located cuts."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = spec_from_file_location("sweep_workload", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a workload module")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def guards(node):
    if type(node) is tuple:
        if node[0] == "if":
            yield node
        yield from guards(node[-2])
        yield from guards(node[-1])


def selected(node, x):
    _, op, a, b, c, _, _ = node
    value = (a * x + b) * x + c
    if op == ">=":
        return value >= 0
    if op == "<":
        return value < 0
    assert op == "=="
    return value == 0


def score(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        return score(node[5] if selected(node, x) else node[6], x)
    left = score(node[1], x)
    right = score(node[2], x)
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    assert node[0] == "*"
    return left * right


def reference(n, expr):
    # Each comparison in this model switches at most once per half.
    # Locate changes by direct predicate queries, without computing roots.
    half = (n + 1) // 2
    cuts = {0, half, n}
    for guard in guards(expr):
        for lo, hi in ((0, half - 1), (half, n - 1)):
            if lo >= hi:
                continue
            initial = selected(guard, lo)
            if initial == selected(guard, hi):
                continue
            while hi - lo > 1:
                middle = (lo + hi) // 2
                if selected(guard, middle) == initial:
                    lo = middle
                else:
                    hi = middle
            assert selected(guard, hi - 1) != selected(guard, hi)
            cuts.add(hi)

    # The entire score is affine between consecutive changes.
    order = sorted(cuts)
    total = 0
    for start, stop in zip(order, order[1:]):
        first = score(expr, start)
        last = score(expr, stop - 1)
        middle = (start + stop - 1) // 2
        assert (score(expr, middle) - first) * (stop - 1 - start) == (
            (last - first) * (middle - start)
        )
        total += (stop - start) * (first + last) // 2
    return total


def main(path):
    workload = load_workload(path)
    seeds = (-10**24, -37, -1, *range(16), 10**25 + 7)
    small = large = 0
    for seed in seeds:
        for n in (*range(18), 31, 64, 113, 227, 449):
            length, expr = workload.generate(seed, n)
            assert length == n
            expected = workload.direct(n, expr)
            got = solve(n, expr)
            assert type(got) is int and got == expected, (seed, n, expected, got)
            assert reference(n, expr) == expected, (seed, n)
            small += 1
        for n in (10**6 + 1, 10**12, 10**15 - 2, 10**15 - 1, 10**15):
            length, expr = workload.generate(seed, n)
            assert length == n
            expected = reference(n, expr)
            got = solve(n, expr)
            assert type(got) is int and got == expected, (seed, n, expected, got)
            large += 1
    print(f"Passed {small} direct and {large} large independent comparisons.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the path to workload.py")
    main(sys.argv[1])
