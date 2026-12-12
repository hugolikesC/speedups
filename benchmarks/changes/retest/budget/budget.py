"""Count exact evaluator calls for TrackedMap and offline cache policies."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import csv
import json
import sys
from pathlib import Path
from typing import NamedTuple


HERE = Path(__file__).resolve().parent
SUITES = (("Initial", "", "FGHJOP", (399989, 771217)),
          ("Retest", "retest", "CDKLMR", (451719, 894631)))


def require(value, detail):
    if not value:
        raise AssertionError(detail)


def load(path):
    spec = spec_from_file_location("local_" + path.parent.name + path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def streams(base):
    for title, folder, keys, seeds in SUITES:
        group = base / folder
        pinned = json.loads((group / "inputs.json").read_text(encoding="utf-8"))
        for family in keys:
            path = group / family / "cases.py"
            require(sha256(path.read_bytes()).hexdigest() == pinned[family], "changed workload")
            fn = load(path).cases
            for seed in seeds:
                pair = list(fn(seed))
                require(len(pair) == 2, "expected two streams")
                for name, evaluate, initial, frames in pair:
                    require(name.startswith(family.lower() + "-"), name)
                    yield title, seed, name, evaluate, initial, frames


SLOTS = (1, 4, 8, 16, 17, 18, 24, 32, 64, 128, 256, "All IDs")
FOCUS = 16


class Row(NamedTuple):
    suite: str
    seed: int
    name: str
    ids: int
    positions: int
    slots: int | str
    tracked: int
    optimum: int
    bypass: int


def checked_calls(evaluate, initial, frames, truth, method):
    """Wrap the actual evaluator to verify invocation counts independently."""
    calls = 0

    def counted(q, read):
        nonlocal calls
        calls += 1
        return evaluate(q, read)

    out = list(method(counted, initial, iter(frames)))
    require(len(out) == len(truth), "wrong number of output frames")
    for row, expected in zip(out, truth):
        require(type(row) is list and len(row) == len(expected), "shape")
        require(all(type(x) is type(y) and x == y for x, y in zip(row, expected)), "output")
    return calls


def analyze(case, offline, tracked_map):
    suite, seed, name, evaluate, initial, frames = case
    state, truth = initial.copy(), []
    for delta, requests in frames:
        state.update(delta)
        truth.append([evaluate(q, state.get) for q in requests])

    pages = offline.trace(evaluate, initial, iter(frames), eager=True)
    n = len(pages)
    require(n == sum(map(len, truth)), "trace length")
    ids = len({q for q, _ in pages})
    width = max(len({item[0] for item in history}) for _, history in pages)
    require(ids > 0, "empty stream")
    checked = {}

    def budget(k):
        if k in checked:
            return checked[k]

        def online(fn, state, rows):
            nonlocal cache
            cache = tracked_map(fn, state, max_entries=k, max_edges=k * width)
            return cache.stream(rows)

        cache = None
        lru = checked_calls(evaluate, initial, frames, truth, online)
        s = cache.stats
        require(s.uncached == 0 and s.hits + s.evaluations == n and
                s.evaluations == lru and s.entries <= k and s.edges <= k * width, "cache")
        require(k < ids or s.evictions == 0, "unexpected eviction at full capacity")

        counts = []
        for bypass in (False, True):
            plan = offline.schedule(pages, k, policy="latest", bypass=bypass)
            expected = n - len(plan)

            def replay(fn, state, rows):
                return offline.replay(fn, state, rows, plan, eager=True)

            # The focus capacity gets a full independent execution of both plans.
            if k == FOCUS:
                require(checked_calls(evaluate, initial, frames, truth, replay) == expected,
                        "wrong plan cost")
            counts.append(expected)
        compulsory, optional = counts
        require(0 < optional <= compulsory <= lru <= n, "impossible counts")
        require(k != 1 or lru == compulsory, "one-slot eviction choice")
        require(k < ids or lru == optional, "all IDs should fit")
        checked[k] = lru, compulsory, optional
        return checked[k]

    for slots in SLOTS:
        k = slots if type(slots) is int else ids
        yield Row(suite, seed, name, ids, n, slots, *budget(k))
    ordered = [checked[k] for k in sorted(checked)]
    for prev, curr in zip(ordered, ordered[1:]):
        require(all(a >= b for a, b in zip(prev, curr)), "nonmonotone counts")


def calculate(repo):
    base = repo / "benchmarks" / "changes"
    offline = load(base / "retest" / "H" / "offline.py")
    tracked = load(repo / "speedups" / "tracked.py").TrackedMap
    rows = [row for case in streams(base) for row in analyze(case, offline, tracked)]
    require(len(rows) == 48 * len(SLOTS) and len({(r.name, r.seed, r.slots)
            for r in rows}) == len(rows), "stream coverage")
    return rows


def report(rows):
    lines = [
        "# TrackedMap calls at bounded capacity",
        "",
        "Each count is a number of evaluator calls. Lower is better. "
        "**Bound** is the offline minimum with compulsory admission and eager "
        "invalidation. **Bypass** allows a miss to skip admission. "
        "All methods start cold for every stream and seed.",
        "",
        "**Matched** counts observations where TrackedMap equals the compulsory "
        "bound. **Captured** is its share of the savings possible at that budget, "
        "using totals across the 24 observations in each suite. "
        "All IDs gives each observation one slot per distinct requested ID.",
    ]
    for title, _, _, seeds in SUITES:
        suite = [r for r in rows if r.suite == title]
        names = sorted({r.name for r in suite})
        positions = sum(r.positions for r in suite if r.slots == FOCUS)
        lines.extend([
            "", f"## {title} applications", "",
            f"{len(names)} streams, seeds {seeds[0]} and {seeds[1]}, "
            f"{positions:,} request positions.",
            "",
            "| Entries | TrackedMap | Bound | Excess | Bypass | Matched | Captured |",
            "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ])
        for slots in SLOTS:
            point = [r for r in suite if r.slots == slots]
            actual = sum(r.tracked for r in point)
            bound = sum(r.optimum for r in point)
            bypass = sum(r.bypass for r in point)
            matches = sum(r.tracked == r.optimum for r in point)
            capture = f"{(positions - actual) / (positions - bound):.1%}" if positions > bound else "—"
            lines.append(f"| {slots} | {actual:,} | {bound:,} | {actual - bound:,} | "
                         f"{bypass:,} | {matches}/{len(point)} | {capture} |")
    lines.extend([
        "", "## Four capacity curves", "",
        "Each cell gives **TrackedMap calls / compulsory bound** at the first "
        "seed of the relevant suite. The trays and meter chart illustrate "
        "large gaps at 16 entries. Both the walks and guide fit at that capacity.",
        "",
        "| Entries | j-tray-yield | o-includes | k-meter-peak | m-guide-index |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ])
    first = {seeds[0] for _, _, _, seeds in SUITES}
    lookup = {(r.name, r.slots): r for r in rows if r.seed in first}
    for slots in SLOTS:
        values = []
        for name in ("j-tray-yield", "o-includes", "k-meter-peak", "m-guide-index"):
            point = lookup[name, slots]
            values.append(f"{point.tracked:,} / {point.optimum:,}")
        lines.append(f"| {slots} | " + " | ".join(values) + " |")
    lines.extend([
        "", f"## Each observation at {FOCUS} entries", "",
        "Positions count all requests, including duplicates. IDs count distinct "
        "requests. The ratio divides TrackedMap calls by the compulsory bound.",
        "",
        "| Stream | Seed | IDs | Positions | TrackedMap | Bound | Bypass | Ratio |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for r in sorted(rows, key=lambda x: (x.suite, x.name, x.seed)):
        if r.slots == FOCUS:
            lines.append(f"| {r.name} | {r.seed} | {r.ids:,} | {r.positions:,} | "
                         f"{r.tracked:,} | {r.optimum:,} | {r.bypass:,} | "
                         f"{r.tracked / r.optimum:.3f} |")
    lines.extend(["", "See [README.md](README.md) for assumptions, checks and reproduction.", ""])
    return "\n".join(lines)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, default=HERE.parents[3],
                     help="repository root containing speedups/ and benchmarks/")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify the saved report")
    mode.add_argument("--csv", action="store_true", help="print all observations")
    args = cli.parse_args()
    rows = calculate(args.repo.resolve())
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(Row._fields)
        writer.writerows(rows)
    elif args.check:
        require((HERE / "RESULTS.md").read_bytes() == report(rows).encode(), "RESULTS.md differs")
        print(f"Verified {len(rows)} capacity observations and RESULTS.md")
    else:
        sys.stdout.write(report(rows))


if __name__ == "__main__":
    main()
