"""Compare exact callback-plus-read charges on recorded edit workloads, without clocks."""
from collections import OrderedDict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "window"), str(HERE.parent / "budget")]
from budget import streams
from pairs import optimize
from penalties import solve
from window import simulate, work


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def costs(evaluate, state, ids):
    """One unit for starting the evaluator and one per read, even if repeated."""
    price, traces = {}, {}
    for q in dict.fromkeys(ids):
        fields = []

        def read(key):
            fields.append(key)
            return state.get(key)

        evaluate(q, read)
        price[q] = 1 + len(fields)
        traces[q] = frozenset(fields)
    return price, traces


def analyze(k, case):
    suite, seed, name, evaluate, initial, frames = case
    state = initial.copy()
    cache = OrderedDict()
    totals = [0]*5
    calls = [0]*5
    gaps = 0
    for delta, ids in frames:
        for key, value in delta.items():
            old = state.get(key)
            if type(old) is type(value) and old == value:
                continue
            state[key] = value
            for q in tuple(cache):
                if key in cache[q]:
                    del cache[q]
        warm = tuple(cache)
        price, traces = costs(evaluate, state, ids)
        fixed = simulate(k, ids, initial=warm, choose=(2, 1))
        panel = simulate(k, ids, initial=warm, choose=(k, len(ids)))
        pairs = optimize(k, ids, price, initial=warm)
        plan = solve(ids, [price[q] for q in ids], k, warm)
        paths = (pairs.baseline, fixed, pairs.trace, panel, plan)
        bill = [work(path, ids, price) for path in paths]
        for i, path in enumerate(paths):
            require(set(path.misses) <= set(pairs.baseline.misses), "lost LRU hit")
            require(len(path.misses) >= len(panel.misses), "call optimum")
            calls[i] += len(path.misses)
            totals[i] += bill[i]
        require(bill[0] >= bill[1] >= bill[2] >= bill[4] == plan.cost, "pair ordering")
        require(bill[0] >= bill[3] >= bill[4], "panel ordering")
        gaps += bill[3] > bill[4]
        for q in ids:
            if q in cache:
                cache.move_to_end(q)
            else:
                if len(cache) == k:
                    cache.popitem(last=False)
                cache[q] = traces[q]
        require(plan.final == tuple(cache) == fixed.end == panel.end == pairs.trace.end,
                "boundary drift")
    # Reconcile three work counts against archived measurements from the
    # actual implementations. The exact planners did not see these counters.
    raw = HERE.parent / "clocks" / f"{suite.lower()}-{k}-315-{seed}.json"
    rows = json.loads(raw.read_bytes())["cases"]
    earlier = next(c["work"] for c in rows if c["name"] == name)
    for i, key in ((0, "lru"), (1, "one"), (3, "panel")):
        require(earlier[key] == [calls[i], totals[i]-calls[i]], "work mismatch")
    return (suite, seed, name, len(frames), *totals, calls[3], calls[4], gaps)


def row(*items):
    print("| " + " | ".join(map(str, items)) + " |")


def main():
    k = 16
    data = [analyze(k, case) for case in streams(HERE.parents[1])]
    require(len(data) == 48, "missing work")
    print("# Charge one per computation and one per field read\n")
    print("Each frame uses a 16-slot cache. The formulas below use known charges from a")
    print("separate direct pass. Planning time and the cost of discovering charges are")
    print("excluded. These are offline comparisons of a work model.\n")
    print("One always takes an available one-step saving. Pairs picks the best mix")
    print("of these steps. Panel minimizes calls in the current list. Exact minimizes")
    print("the charge while preserving each LRU hit and the final LRU state.")
    print("Gap counts frames where the exact charge is lower than Panel's.\n")
    row("Suite", "Seed", "Stream", "Frames", "LRU", "One", "Pairs", "Panel", "Exact",
        "Panel calls", "Exact calls", "Gap")
    row("---", "---:", "---", *(["---:"]*9))
    for suite in ("Initial", "Retest"):
        group = [r for r in data if r[0] == suite]
        require(len(group) == 24, suite)
        row(suite, "Both", "All", *map(sum, zip(*(r[3:] for r in group))))
    for result in data:
        row(*result)
    print("\n[Solver and assumptions](README.md) · [Paired time measurements](../clocks/README.md)")


if __name__ == "__main__":
    main()
