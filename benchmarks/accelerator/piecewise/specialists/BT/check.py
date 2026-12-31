"""Check literal sessions and independently bracket staffing transitions."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(filename):
    spec = spec_from_file_location("ticket_window_workload", filename)
    if spec is None or spec.loader is None:
        raise ValueError("expected a workload.py path")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def polynomial(rule, x):
    return (rule[2] * x + rule[3]) * x + rule[4]


def selected(rule, x):
    value = polynomial(rule, x)
    if rule[1] == ">=":
        return value >= 0
    assert rule[1] == "<"
    return value < 0


def price(node, x):
    if type(node) is int:
        return node
    if node[0] == "if":
        return price(node[5] if selected(node, x) else node[6], x)
    assert node[0] == "*"
    return price(node[1], x) * price(node[2], x)


def transition(rule, lo, hi, previous):
    """Find the first slot whose truth value differs from previous."""
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if selected(rule, mid) == previous:
            lo = mid
        else:
            hi = mid
    return hi


def bracket_total(n, expr, seen):
    if not n:
        return 0
    _, windows, fee = expr
    middle = n // 2
    change = transition(fee, -1, n, True)
    assert change == n or not selected(fee, change)
    assert change == 0 or selected(fee, change - 1)
    cuts = {0, change, n}
    spans = []
    for rule in (windows, windows[6]):
        assert selected(rule, middle)
        start = transition(rule, -1, middle, False)
        end = transition(rule, middle, n, True)
        assert selected(rule, start) and selected(rule, end - 1)
        assert start == 0 or not selected(rule, start - 1)
        assert end == n or not selected(rule, end)
        if start and polynomial(rule, start) == 0:
            seen.add("integer root")
        if start and polynomial(rule, start) > 0:
            seen.add("between slots")
        if end == change:
            seen.add("touching")
        if start < change < end:
            seen.add("overlap")
        if end < change:
            seen.add("disjoint")
        cuts.update((start, end))
        spans.append((start, end))
    if spans[0] == spans[1]:
        seen.add("coincident")
    # All comparisons are fixed inside each half-open segment.
    edges = sorted(cuts)
    total = 0
    for start, end in zip(edges, edges[1:]):
        amount = price(expr, start)
        assert amount == price(expr, end - 1)
        total += amount * (end - start)
    return total


def main(filename):
    workload = load_workload(filename)
    small = large = 0
    short_edges, long_edges = set(), set()
    for seed in range(16):
        for n in range(48):
            count, expr = workload.generate(seed, n)
            got = solve(count, expr)
            want = workload.direct(count, expr)
            assert type(got) is int and got == want, (seed, n, got, want)
            assert got == bracket_total(n, expr, short_edges)
            small += 1

    for seed in (*range(24), -663, 10**24):
        for n in (10**9 + 37, 10**12, 10**15 - 1, 10**15):
            count, expr = workload.generate(seed, n)
            got = solve(count, expr)
            want = bracket_total(n, expr, long_edges)
            assert type(got) is int and got == want, (seed, n, got, want)
            large += 1
    assert {"coincident", "touching", "overlap", "disjoint"} <= short_edges
    assert {"integer root", "between slots", "overlap", "disjoint"} <= long_edges
    print(small, "literal sessions and", large, "large mathematical controls passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    main(sys.argv[1])
