"""Verify the paired records and print a complete Markdown report."""
import argparse
from fractions import Fraction
from math import exp, fsum, log
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial as t


def records():
    both = {}
    previous = None
    for version in ("313", "315"):
        path = HERE / f"py{version}.json"
        record = t.verify(t.read(path))
        env = record["runtime"]
        t.need(env["python"].startswith("3." + version[1:] + "."), path.name)
        cases = {k: [v["info"], v["order"], v["work"]] for k, v in record["cases"].items()}
        observed = t.fingerprint([env["os"], env["machine"], cases])
        t.need(previous in (None, observed), "source, host, input or work disagreement")
        previous = observed
        both[path.name] = record
    return both


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|---|" + "---:|" * (len(head) - 1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def twice(row, m, index):
    values = sorted(pair[index] for pair in row["ns"][m])
    return values[3] + values[4]


def nanos(x):
    return f"{x//2:,}" + (".5" if x % 2 else "")


def result(base, learned):
    if base == learned:
        return "Tie"
    return ("W " if base > learned else "L ") + f"{base / learned:.4f}×"


def compare(rows, baseline):
    ratios = {k: Fraction(r[baseline], r["CL"]) for k, r in rows.items()}
    total = sum(r[baseline] for r in rows.values()) / sum(r["CL"] for r in rows.values())
    geo = exp(fsum(map(log, ratios.values())) / len(rows))
    wins = sum(r > 1 for r in ratios.values())
    losses = sum(r < 1 for r in ratios.values())
    worst = min(sorted(ratios), key=ratios.get)
    return [baseline, f"{total:.4f}", f"{geo:.4f}", wins, len(rows)-wins-losses, losses,
            f"{float(ratios[worst]):.4f}", f"{float(max(ratios.values())):.4f}", worst]


def render(both):
    sums, ratios, full, setup, memory, calls, discovery = [], [], [], [], [], [], []
    for file, record in both.items():
        version = record["runtime"]["python"]
        cases = record["cases"]
        med = {k: {m: twice(r, m, 0) for m in t.METHODS} for k, r in cases.items()}
        sums.append([f"[{version}]({file})", *(f"{sum(x[m] for x in med.values())/2e6:.4f}"
                                               for m in t.METHODS)])
        for m in t.METHODS[:-1]:
            ratios.append([version, *compare(med, m)])
        for k, row in sorted(cases.items()):
            full.append([version, k, *(nanos(med[k][m]) for m in t.METHODS),
                         *(result(med[k][m], med[k]["CL"]) for m in t.METHODS[:-1])])
            setup.append([version, k, *(nanos(twice(row, m, 1)) for m in t.METHODS)])
            memory.append([version, k, *(" / ".join(f"{row['memory'][m][part]/1024:.1f}"
                           for part in ("live", "peak", "after")) for m in t.METHODS)])
            if version.startswith("3.13."):
                info = row["info"]
                work = row["work"]
                calls.append([k, info["rows"], info["payloads"], info["keys"],
                              *(work[m]["calls"] for m in t.METHODS)])
                discovery.append([k, *(work["CL"][f] for f in (*t.FIELDS, "entries"))])

    host = next(iter(both.values()))["runtime"]
    print("# Conditional memoization on integer records\n")
    print(f"The [fixed plan](PLAN.md) covers six synthetic streams with two seeds each on "
          f"{host['os']} {host['machine']}. Direct evaluates every payload. Payload uses a "
          "64-entry LRU on the full payload. Hand uses a 64-entry LRU on selected arguments. "
          "CL learns up to two paths with 64 results in total. Every method assembles and "
          "retains all ordered answers through the clock.\n")
    print("## Sum of median total times in milliseconds\n")
    table(["CPython", *t.METHODS], sums)
    print("## CL relative to each baseline\n")
    print("Ratios divide baseline time by CL time. Above one favors CL. Sum divides total "
          "times, Geo gives each stream equal weight and Worst identifies the minimum ratio. "
          "The comparisons include setup, key discovery and validation, evictions, computation, "
          "output construction and program release. Each median uses eight balanced passes "
          "following one excluded warm pass. Seed pairs repeat a design.\n")
    table(["CPython", "Baseline", "Sum", "Geo", "Wins", "Ties", "Losses", "Min", "Max", "Worst"],
          ratios)
    print("## Every total median in nanoseconds\n")
    print("W or L gives CL's strict win or loss before rounding.\n")
    table(["CPython", "Stream", *t.METHODS, *("vs " + m for m in t.METHODS[:-1])], full)
    print("## Numerical operation calls outside timing\n")
    print("Both runtimes agree. Keys counts distinct selected argument tuples. A hit saves "
          "one operation. Hand can combine distinct paths giving equal arguments. CL can "
          "incur a new evaluation for every record even with very few distinct keys.\n")
    table(["Stream", "Rows", "Payloads", "Keys", *t.METHODS], calls)
    print("## CL bookkeeping outside timing\n")
    print("Probes count projection lookups. Fields and write_fields count reads for probes and "
          "stores. Forwarded counts reads through the tracing proxy. Builds and drops refer to "
          "path tables, evicted to individual results and entries to results still resident. "
          "Wide counts rejected long traces. Bypass counts ordinary calls during a pause.\n")
    table(["Stream", *t.FIELDS, "entries"], discovery)
    print("## Setup medians in nanoseconds\n")
    print("Building the fresh program and empty cache is part of the total. The first call "
          "occurs after this setup timestamp. These short spans include clock overhead.\n")
    table(["CPython", "Stream", *t.METHODS], setup)
    print("## Traced allocations in KiB, live / peak / after release\n")
    print("One separate pass per cell. Live and peak cover the run through the final answer. "
          "After release keeps all answers but releases the program and cache. Preloaded "
          "catalogs, input payloads and interpreter startup are outside tracing. These values "
          "include allocation effects such as free lists and shared output objects.\n")
    table(["CPython", "Stream", *t.METHODS], memory)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    render(records())
