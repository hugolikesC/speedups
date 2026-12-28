"""Verify both recordings and write the full Markdown report to stdout."""
import argparse
from math import exp, fsum, log
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial
from trial import METHODS, e, t


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|---|" + "---:|" * (len(head)-1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def records():
    previous = None
    entries = {}
    for version in ("313", "315"):
        filename = f"py{version}.json"
        data = trial.verify(t.read(HERE / filename))
        env = data["runtime"]
        t.need(env["python"].startswith("3." + version[1:] + "."), filename)
        observed = {k: [r["info"], r["work"], r["order"]] for k, r in data["cases"].items()}
        signature = t.wire([env["os"], env["machine"], observed])
        t.need(previous is None or signature == previous, "runtime disagreement")
        previous = signature
        entries[filename] = data
    return entries


def ns(twice):
    return f"{twice//2:,}" + (".5" if twice % 2 else "")


def result(base, shared):
    if base == shared:
        return "Tie"
    return ("W " if base > shared else "L ") + f"{base/shared:.4f}×"


def comparison(values, base):
    pairs = [(r[base], r["Shared"]) for r in values]
    ratios = [a/b for a, b in pairs]
    total = sum(a for a, b in pairs) / sum(b for a, b in pairs)
    geo = exp(fsum(map(log, ratios)) / len(pairs))
    wins, losses = sum(a > b for a, b in pairs), sum(a < b for a, b in pairs)
    return [base, f"{total:.4f}", f"{geo:.4f}", wins, len(pairs) - wins - losses, losses,
            f"{min(ratios):.4f}", f"{max(ratios):.4f}"]


def render(entries):
    totals, comparisons, details, stats, memory, workload = [], [], [], [], [], []
    for filename, data in entries.items():
        runtime = data["runtime"]["python"]
        label = f"[{runtime}]({filename})"
        cases = data["cases"]
        for field, cost in enumerate(("Full", "First")):
            rows = {k: {m: e.twice_median(r, m, field) for m in METHODS} for k, r in cases.items()}
            totals.append([label, cost, *(f"{sum(v[m] for v in rows.values())/2e6:,.4f}" for m in METHODS)])
            for base in METHODS[:-1]:
                comparisons.append([runtime, cost, *comparison(rows.values(), base)])
            for key, row in sorted(rows.items()):
                details.append([runtime, cost, key, *(ns(row[m]) for m in METHODS),
                                *(result(row[m], row["Shared"]) for m in METHODS[:-1])])
        for key, row in sorted(cases.items()):
            mem = row["memory"]
            memory.append([runtime, key, *[f"{mem[m]['live']/1024:,.1f} / {mem[m]['peak']/1024:,.1f}"
                                            for m in METHODS]])
            if not runtime.startswith("3.13."):
                continue
            info = row["info"]
            workload.append([key, *(f"{info[k]:,}" for k in ("initial", "edits", "moves", "visits",
                                                              "supplied_bytes", "full_bytes"))])
            for m, work in ((m, row["work"][m]) for m in METHODS):
                cache = work.get("cache", {})
                stats.append([key, m, " / ".join(f"{x:,}" for x in work["stages"]),
                              f"{work['bytes']:,}", work.get("merges", "—"),
                              *(cache.get(k, "—") for k in ("hits", "misses", "evictions", "entries"))])

    env = next(iter(entries.values()))["runtime"]
    print("# Shared transforms and ordered reductions\n")
    print(f"The [fixed study](PLAN.md) uses four synthetic applications with two seeds each on "
          f"{env['os']} {env['machine']}. One producer supplies changed or moved records. The "
          "initial pieces and event payloads are already available. All methods pay for producer "
          "maintenance, computing three answers per revision and releasing the engine.\n")
    print("Full is the entire stream. First runs from construction through the first three answers "
          "and is included in Full. Each row uses the median of eight scored passes after one "
          "warmup. Independent scans three times. Fused scans once. LRU caches a complete decoded "
          "row but still traverses the list. Shared caches maps and ordered subtrees.\n")
    print("## Sums of stream medians in milliseconds\n")
    table(["CPython", "Cost", *METHODS], totals)
    print("## Shared against each baseline\n")
    print("Ratios divide baseline time by Shared time. Above one favors Shared. Sum divides "
          "totals. Geo weights the eight streams equally. Min and max are individual ratios. "
          "The two seeds of an application share one design.\n")
    table(["CPython", "Cost", "Baseline", "Sum", "Geo", "Wins", "Ties", "Losses", "Min", "Max"],
          comparisons)
    print("## Every stream in nanoseconds\n")
    print("W and L indicate a strict Shared win or loss against the named baseline before rounding.\n")
    table(["CPython", "Cost", "Stream", *METHODS, *("vs " + m for m in METHODS[:-1])], details)
    print("## Separate traced allocations in KiB, live / peak\n")
    print("Each cell comes from one untimed pass with fresh input objects made at delivery. "
          "Live is sampled after the last reply while the producer, caches and all replies are "
          "still present. Peak covers that same run through the last reply. These are Python "
          "allocation traces. The stored scenario fixtures and interpreter startup are excluded.\n")
    table(["CPython", "Stream", *METHODS], memory)
    print("## Stream sizes\n")
    print("Visits and full bytes are totals for one complete traversal at every revision. "
          "Supplied bytes count the initial pieces and replacement payloads once.\n")
    table(["Stream", "Initial pieces", "Edits", "Moves", "Visits", "Supplied bytes", "Full bytes"],
          workload)
    print("## Calls and cache behavior outside timing\n")
    print("Both runtimes agree. Stage counts follow the declared common pipeline from left to "
          "right. Bytes count inputs to the first stage, excluding hash and equality checks. "
          "Merges count Shared's explicit reducers. The list methods update scalar accumulators "
          "directly. LRU counts whole parsed rows. Shared counts map and subtree entries together. "
          "A dash means that measure does not apply.\n")
    table(["Stream", "Method", "Stage calls", "Bytes", "Merges", "Hits", "Misses", "Evictions",
           "Final entries"], stats)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    render(records())
