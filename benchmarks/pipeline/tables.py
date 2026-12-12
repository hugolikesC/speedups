"""Audit application observations and print primary and matched tables."""
from __future__ import annotations

import argparse
from random import Random
from statistics import median
import sys

import trial as first
from trial import HERE, t
from sequence_report import table, ms

sys.path.insert(0, str(HERE / "matched"))
import measure as matched


def title(label):
    filename = HERE / label / "README.md"
    return filename.read_text(encoding="utf8").splitlines()[0].lstrip("# ")


def summary(record, methods, index, rows_key="rounds"):
    times = {}
    for key, item in record["cases"].items():
        measured = item[rows_key][1:]
        t.need(len(measured) == 8, (key, "measured rounds"))
        times[key] = {m: median(r["ns"][m][index] for r in measured) for m in methods}
    totals = {m: sum(t[m] for t in times.values()) for m in methods}
    return times, totals


def cycle_record(tag, original):
    folder = HERE / "cycles"
    data = t.read(folder / f"py{tag}-cycle.json")
    t.need(data["python"] == original["python"] and data["machine"] == original["machine"]
           and data["public_record_sha256"] == t.read(HERE / "py313.json")["sha256"]
           and data["hash_seed"] == t.HASH_SEED
           and data["script_sha256"] == t.digest((folder / "cycle.py").read_bytes()), "cycle sources")
    keys = {f"{app}/{seed}" for app in "JKLMNOPQ" for seed in first.SEEDS}
    t.need(set(data["cases"]) == keys, "cycle comparison")
    methods = ("original", "no_cycles")
    times = {}
    for key, rows in data["cases"].items():
        order = [0, 1] * 4
        Random(int(t.digest(key.encode())[:16], 16)).shuffle(order)
        for row, i in zip(rows, order, strict=True):
            t.need(row["first"] == methods[i] and set(row["ns"]) == set(methods), "cycle order")
            for early, total in row["ns"].values():
                t.need(type(early) is type(total) is int and 0 < early < total, "cycle clock")
        times[key] = tuple(median(r["ns"][m][1] for r in rows) for m in methods)
    a, b = map(sum, zip(*times.values()))
    return [data["python"], ms(a), ms(b), f"{a/b:.3f}×", sum(x > y for x, y in times.values())]


def load(replay):
    original, follow, cycles = {}, {}, []
    for tag in ("313", "315"):
        path = f"py{tag}.json"
        for module, records in ((first, original), (matched, follow)):
            data = module.verify(t.read(module.HERE / path), replay=replay)
            version = data["python"]
            t.need(data["implementation"] == "CPython" and version.startswith("3." + tag[1:] + "."),
                   path)
            records[version] = data
            for k, c in data["cases"].items():
                ref = next(iter(original.values()))["cases"][k]["info"]
                for f in ("input_sha256", "output_sha256", "frames", "bytes"):
                    t.need(ref[f] == c["info"][f], (version, k, f))
        cycles.append(cycle_record(tag, original[version]))
    return original, follow, cycles


def tables(records, methods, comparisons, reference, challenger, prefix):
    summary_rows, pairs = [], []
    entries = {}
    for version, data in records.items():
        tag = "".join(version.split(".")[:2])
        for i, window in ((1, "Stream"), (0, "First")):
            times, sums = summary(data, methods, i)
            if i:
                entries[version] = times
            link = f"[{version}]({prefix}py{tag}.json)"
            summary_rows.append([link, window, *(ms(sums[m]) for m in methods)])
            for a, b in comparisons:
                ratios = [r[a]/r[b] for r in times.values()]
                wins = sum(x > 1 for x in ratios)
                ties = sum(x == 1 for x in ratios)
                pairs.append([version, window, a + " / " + b, f"{sums[a]/sums[b]:.3f}×",
                              wins, len(times)-wins-ties, ties, f"{min(ratios):.2f}×",
                              f"{median(ratios):.2f}×", f"{max(ratios):.2f}×"])
    table(["CPython", "Window", *methods], summary_rows)
    print("A win means the method on the right took less time than the one on the left. "
          "The overall ratio divides sums of medians. Min, middle and max are across "
          "the 22 individual ratios. First is the first response, included in Stream.\n")
    table(["CPython", "Window", "Comparison", "Overall", "Wins", "Losses", "Ties",
           "Min", "Middle", "Max"], pairs)
    for version, times in entries.items():
        print(f"### Whole streams on CPython {version}\n")
        rows = []
        for k, r in sorted(times.items()):
            label = f"[{k}]({k[0]}/README.md)"
            eligible = [m for m in methods if m not in matched.RAW]
            best = min(eligible, key=r.get)
            rows.append([label, *(ms(r[m]) for m in methods), best,
                         f"{r[reference]/r[challenger]:.2f}×"])
        table(["App and seed", *methods, "Fastest complete reply", reference+" / "+challenger], rows)


def render(original, follow, cycles):
    print("# Full applications, then the same calculations with matched writers\n")
    print("Each time is in milliseconds. One excluded warm pass precedes eight measured "
          "rounds with balanced order. Each clock starts before constructing a new engine. "
          "Every complete reply stays alive until the full clock ends, after releasing the engine. "
          "The original and follow-up tables come from separate runs. The raw recordings "
          "are linked by interpreter in each section.\n")
    print("## Original application comparison\n")
    print("Hand uses the independent application. Reachable recomputes the graph, Sweep "
          "uses A and Ordered uses the selected F with a full, cycle-free scalar writer. "
          "Unchanged reuses identical answers. Versioned assigns versions and uses "
          "SnapshotEncoder. Fragments updates individual pieces, and Blocks updates "
          "eight-row groups. All four use F. The [primary comparison](PLAN.md) is "
          "Hand / Fragments. Some hand-written implementations include cycle checks.\n")
    tables(original, first.METHODS, (("Hand", "Fragments"), ("Hand", "Ordered"),
                                    ("Ordered", "Fragments")), "Hand", "Fragments", "")
    print("## One flag in eight direct programs\n")
    print("The [separate cycle check](cycles/README.md) changes only the encoder flag in "
          "J to Q. The rows contain no cycles. I and S already disabled the check and R uses "
          "integer formatting. Each input has eight measured pairs.\n")
    table(["CPython", "Original", "Cycle checks off", "Ratio", "Wins out of 16"], cycles)
    print("## Matched follow-up\n")
    print("Hand and Fast are the original and cycle-free direct applications. For the six "
          "[matched variants](matched/PLAN.md), Hand uses the hand-written calculations and "
          "Graph uses F. Raw returns complete tuples and omits JSON. Whole and Parts use "
          "identical output writers for both calculators. Each Parts writer reuses exact "
          "fragments when scalar outputs stay the same. The two Raw methods are excluded "
          "from the fastest complete reply column. All applications were known at this stage.\n")
    comparisons = (("HandRaw", "GraphRaw"), ("HandWhole", "GraphWhole"),
                   ("HandParts", "GraphParts"), ("HandWhole", "HandParts"),
                   ("GraphWhole", "GraphParts"), ("Fast", "HandParts"), ("Fast", "GraphParts"))
    tables(follow, matched.METHODS, comparisons, "HandParts", "GraphParts", "matched/")
    print("## What each input contains\n")
    print("Same counts replies identical to the preceding one. Calls are instrumented "
          "separately. All F variants use the same calculator. The application defines the "
          "calculation graph and supplies complete input edits before timing. Transport, "
          "imports and preparing those edits are excluded.\n")
    cases = next(iter(original.values()))["cases"]
    details = []
    for k, case in sorted(cases.items()):
        info = case["info"]
        label = f"[{title(k[0])}]({k[0]}/README.md) {k[2:]}"
        cols = [info[f] for f in ("nodes", "targets", "writes", "frames", "same", "bytes")]
        cols += [info["calls"][p] for p in ("Reachable", "Sweep", "Ordered")]
        details.append([label, *(f"{v:,}" for v in cols)])
    table(["Application and seed", "Nodes", "Rows", "Writes", "Replies", "Same", "Bytes",
           "Reachable calls", "A calls", "F calls"], details)
    print("All rows come from two seeds per application on one host. The two Python "
          "versions repeat the same inputs. The paired implementations are intended to "
          "isolate work, and a full application may incur other costs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="also re-run all variants")
    flags = parser.parse_args()
    render(*load(flags.replay))
