"""Check panel, LRU, MRU and clairvoyant call counts on published applications."""
from argparse import ArgumentParser
import csv
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from typing import NamedTuple

from check import Watch, require
from lookahead import PanelMap


HERE = Path(__file__).resolve().parent
SLOTS = (16, 17, 18, 23, 24, 35, 36, 64, 256)


class Row(NamedTuple):
    suite: str
    name: str
    seed: int
    positions: int
    slots: int
    lru: int
    panel: int
    mru: int
    optimum: int


def analyze(case, offline, tracked):
    suite, seed, name, evaluate, initial, frames = case
    pages = offline.trace(evaluate, initial, iter(frames), eager=True)
    width = max(len({item[0] for item in history}) for _, history in pages)
    truth, state = [], initial.copy()
    for delta, ids in frames:
        state.update(delta)
        truth.append([evaluate(q, state.get) for q in ids])

    def test(method, **kwargs):
        calls = 0

        def counted(q, read):
            nonlocal calls
            calls += 1
            return evaluate(q, read)

        cache = method(counted, initial, **kwargs)
        mask = []
        for (delta, ids), expected in zip(frames, truth):
            cache.update(delta)
            watched = Watch(ids, lambda: calls)
            result = cache(watched)
            require(len(result) == len(watched.misses) == len(expected), "wrong shape")
            require(all(type(x) is type(y) and x == y for x, y in zip(result, expected)),
                    "wrong value")
            mask.extend(watched.misses)
        if method is PanelMap:
            require(calls == cache.evaluations and cache.hits + calls == len(pages), "panel")
        else:
            require(calls == cache.stats.evaluations and cache.stats.uncached == 0, "LRU")
        require(sum(mask) == calls and len(mask) == len(pages), "count")
        return mask

    for k in SLOTS:
        lru = test(tracked, max_entries=k, max_edges=k * width)
        panel = test(PanelMap, max_entries=k)
        mru = test(PanelMap, max_entries=k, policy="mru")
        require(all(p <= l for p, l in zip(panel, lru)), (name, seed, k, "lost an LRU hit"))
        bound = offline.minimum(pages, k, policy="latest", bypass=False)
        require(bound <= min(sum(panel), sum(mru)), "below offline optimum")
        yield Row(suite, name, seed, len(pages), k, sum(lru), sum(panel), sum(mru), bound)


def calculate(repo):
    base = repo / "benchmarks" / "changes"
    spec = spec_from_file_location("budget", base / "retest" / "budget" / "budget.py")
    budget = module_from_spec(spec)
    spec.loader.exec_module(budget)
    offline = budget.load(base / "retest" / "H" / "offline.py")
    tracked = budget.load(repo / "speedups" / "tracked.py").TrackedMap
    rows = [r for case in budget.streams(base) for r in analyze(case, offline, tracked)]
    require(len(rows) == 48 * len(SLOTS) and
            len({(r.name, r.seed, r.slots) for r in rows}) == len(rows), "missing rows")
    return rows


def report(rows):
    lines = [
        "# Calls with the current request list visible",
        "",
        "Counts sum over two seeds per application. Each stream starts cold. "
        "Panel is the current-list rule, LRU is TrackedMap, and MRU always "
        "evicts the most recently used entry. Bound is the minimum with "
        "the whole future known and compulsory admission.",
        "",
        "Savings count LRU calls avoided. Wins count strict reductions "
        "against LRU across 24 observations. W/T/L shows panel wins, ties "
        "and losses against MRU. Every individual LRU hit was preserved.",
    ]
    for title in ("Initial", "Retest"):
        total = sum(r.positions for r in rows if r.slots == 16 and r.suite == title)
        lines.extend(["", f"## {title} applications", "",
                      f"{total:,} ordered requests at each capacity.",
                      "",
                      "| Entries | LRU | Panel | Savings | Wins | MRU | W/T/L | Bound |",
                      "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for k in SLOTS:
            group = [r for r in rows if r.slots == k and r.suite == title]
            a, b, c, d = (sum(getattr(r, col) for r in group)
                          for col in ("lru", "panel", "mru", "optimum"))
            wins = sum(r.panel < r.lru for r in group)
            w = sum(r.panel < r.mru for r in group)
            loss = sum(r.panel > r.mru for r in group)
            lines.append(f"| {k} | {a:,} | {b:,} | {a-b:,} | {wins} | {c:,} | "
                         f"{w}/{len(group)-w-loss}/{loss} | {d:,} |")
    lines.extend(["", "## Near the number of requests per refresh", "",
                  "These examples use the first registered seed of each suite.",
                  "",
                  "| Stream | Entries | LRU | Panel | MRU | Bound |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"])
    for name, seed, sizes in (("j-tray-yield", 399989, (16, 17, 18)),
                              ("k-meter-peak", 451719, (16, 23, 24)),
                              ("r-seminar-rooms", 451719, (16, 35, 36))):
        for r in rows:
            if r.name == name and r.seed == seed and r.slots in sizes:
                lines.append(f"| {name} | {r.slots} | {r.lru:,} | {r.panel:,} | "
                             f"{r.mru:,} | {r.optimum:,} |")
    lines.extend(["", "## All observations with 16 entries", "",
                  "| Stream | Seed | Requests | LRU | Panel | MRU | Bound |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for r in sorted(rows, key=lambda row: (row.suite, row.name, row.seed)):
        if r.slots == 16:
            lines.append(f"| {r.name} | {r.seed} | {r.positions:,} | {r.lru:,} | "
                         f"{r.panel:,} | {r.mru:,} | {r.optimum:,} |")
    lines.extend(["", "See [README.md](README.md) for the model, limitations and checks.", ""])
    return "\n".join(lines)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, default=HERE.parents[3])
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify RESULTS.md")
    mode.add_argument("--csv", action="store_true", help="print every capacity observation")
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
