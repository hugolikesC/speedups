"""When should a parcel-status dashboard build an index? Python 3.10+."""

from bisect import bisect_left
import argparse
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns as now

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from speedups import AdaptiveQuery

SIZE = 65_536
WEIGHTS = (14, 11, 9, 7, 6, 4, 3, 2, 1, 1)
WIDTHS = (64, 512, 4096, 16384, 32768)
DEMAND = (1, 16, 32, 64, 96, 128, 160, 192, 256, 384, 512, 768, 1024, 1536, 2048)
METHODS = ("direct", "eager", "hybrid", "half", "online", "double")


def snapshot(rng):
    return bytes(rng.choices(range(len(WEIGHTS)), weights=WEIGHTS, k=SIZE))


def requests(rng, widths, n):
    rows = []
    for _ in range(n):
        width = rng.choice(widths)
        a = rng.randrange(SIZE - width + 1)
        rows.append((rng.randrange(len(WEIGHTS)), a, a + width))
    return rows


def build(events):
    positions = [[] for _ in WEIGHTS]
    for i, code in enumerate(events):
        positions[code].append(i)
    return positions


def lookup(positions, request):
    code, a, b = request
    row = positions[code]
    start = bisect_left(row, a)
    return bisect_left(row, b, start) - start


def direct(events, rows):
    return [events.count(code, a, b) for code, a, b in rows]


def indexed(positions, rows):
    return [lookup(positions, q) for q in rows]


def measure(methods, expected, rounds, rng):
    times = {k: [] for k in methods}
    order = list(methods)
    for r in range(rounds + 1):
        rng.shuffle(order)
        for name in order:
            fn = methods[name]
            start = now()
            out = fn()
            ns = now() - start
            if out != expected:
                raise AssertionError(f"Wrong result from {name}")
            if r:
                times[name].append(ns)
            del out
    return times


def calibrate(seed, rounds):
    """Estimate costs on a separate snapshot and windows, with no policy runs."""
    rng = Random(seed)
    events = snapshot(rng)
    batches = {w: requests(rng, [w], 32) for w in WIDTHS}
    samples = {}
    start = now()
    setup = []
    for r in range(rounds + 1):
        t = now()
        build(events)  # includes releasing the temporary table
        ns = now() - t
        if r:
            setup.append(ns)
    positions = build(events)
    for width, rows in batches.items():
        methods = {"direct": lambda: direct(events, rows),
                   "prepared": lambda: indexed(positions, rows)}
        samples[width] = measure(methods, direct(events, rows), rounds, rng)
    del positions
    quotes = {w: tuple(max(1, round(median(t[k]) / 32)) for k in ("direct", "prepared"))
              for w, t in samples.items()}
    elapsed = now() - start
    return dict(build_ns=int(median(setup)), quote_ns=quotes, elapsed_ns=elapsed,
                build_trials_ns=setup, batch_size=32, batch_trials_ns=samples)


def plans(events, rates):
    costs, setup = rates["quote_ns"], rates["build_ns"]

    def quote(q):
        return costs[q[2] - q[1]]

    def eager(rows):
        return indexed(build(events), rows)

    def hybrid(rows):
        table = build(events)
        out = []
        for q in rows:
            d, p = quote(q)
            out.append(lookup(table, q) if p < d else events.count(*q))
        return out

    def engine(budget):
        return AdaptiveQuery(lambda q: events.count(*q), lambda: build(events), lookup,
                             build_cost=budget, quote=quote)

    def run(rows, budget):
        selector = engine(budget)
        return [selector.query(q) for q in rows]

    methods = {"direct": lambda rows: direct(events, rows), "eager": eager, "hybrid": hybrid}
    budgets = {"half": (setup + 1) // 2, "online": setup, "double": 2 * setup}
    for name, cost in budgets.items():
        methods[name] = lambda rows, b=cost: run(rows, b)
    return methods, engine, budgets


def profile(events, rows, grid, rates, rounds, rng):
    methods, factory, budgets = plans(events, rates)
    reference = direct(events, rows)
    trace = {}
    for name, setup in budgets.items():
        engine = factory(setup)
        for q, want in zip(rows, reference):
            if engine.query(q) != want:
                raise AssertionError("Wrong online answer")
            c = engine.costs
            if c.online * setup > (2 * setup - 1) * c.optimum:
                raise AssertionError("Quoted-cost bound failed")
        trace[name] = dict(built_at=c.built_at, prepared_calls=c.prepared_calls)
        del engine
    samples = {}
    for n in grid:
        prefix = rows[:n]
        jobs = {k: lambda f=f: f(prefix) for k, f in methods.items()}
        samples[n] = measure(jobs, reference[:n], rounds, rng)
    return dict(trace=trace, trials_ns=samples)


def grid_report(profile):
    rows = sorted((int(n), {m: median(r[m]) for m in METHODS})
                  for n, r in profile["trials_ns"].items())
    crossings = {}
    for method in METHODS[1:]:
        # First sampled prefix that wins and stays ahead for all larger samples.
        start = None
        for n, t in reversed(rows):
            if t[method] >= t["direct"]:
                break
            start = n
        crossings[method] = start
    return rows, crossings


def experiment(seed, rounds, quick):
    check_edges()
    rates = calibrate(seed, rounds)
    events = snapshot(Random(seed + 1))
    groups = {
        "mixed": (WIDTHS, DEMAND),
        "short": ((64,), (1, 64, 512, 2048)),
        "wide": ((32768,), (1, 16, 32, 64, 128, 256, 512)),
    }
    profiles = {}
    for i, (name, (widths, grid)) in enumerate(groups.items()):
        if quick:
            grid = (1, 64, 256)
        rows = requests(Random(seed + 2 + i), widths, max(grid))
        profiles[name] = profile(events, rows, grid, rates, rounds, Random(seed + 5 + i))
    return dict(runtime=platform.python_implementation(), python=platform.python_version(),
                os=platform.system(), machine=platform.machine(), seed=seed, rounds=rounds,
                size=SIZE, source_weights=WEIGHTS, quick=quick, calibration=rates, profiles=profiles)


def check_edges():
    for data in (b"", bytes([3]), bytes([2, 1, 0, 1, 1, 9])):
        rows = [(code, a, b) for code in range(len(WEIGHTS))
                for a in range(len(data) + 1) for b in range(a, len(data) + 1)]
        expected = [sum(value == code for value in data[a:b]) for code, a, b in rows]
        if direct(data, rows) != expected or indexed(build(data), rows) != expected:
            raise AssertionError("Invalid boundary or missing-status result")


def show(data):
    rates = data["calibration"]
    print(f"{data['runtime']} {data['python']}, {data['rounds']} rounds, {data['size']} events")
    print("Setup quote in ns", rates["build_ns"], "direct/prepared quotes", rates["quote_ns"])
    for name, profile in data["profiles"].items():
        rows, crossings = grid_report(profile)
        print(f"\n{name}, median microseconds including construction and disposal")
        print(" requests", "".join(f"{m:>12s}" for m in METHODS))
        for n, times in rows:
            print(f"{n:9d}", "".join(f"{times[m] / 1e3:12.1f}" for m in METHODS))
        print("First sustained win against direct", crossings)
        print("Choices over longest stream", profile["trace"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42719)
    parser.add_argument("--rounds", type=int, default=7)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--report", type=Path, help="Summarize a saved JSON run")
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("Use positive rounds")
    if args.report:
        output = json.loads(args.report.read_text())
    else:
        output = experiment(args.seed, args.rounds, args.quick)
    if args.json:
        print(json.dumps(output, separators=(",", ":"), allow_nan=False))
    else:
        show(output)
