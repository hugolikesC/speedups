"""Show all eligible methods and comparison times with no replacement primary."""
import argparse
from math import prod

import benchmark as bench
import tables as t


def groups():
    for stage in bench.FAMILIES:
        for tag in t.VERSIONS:
            files, runs = t.load(bench.HERE, stage, tag, bench.SEEDS, bench.verify)
            fixed = [m for m in bench.FIXED if m in runs[0]["methods"]]
            yield t.comparison(files, runs, extra=fixed)


def summary(data):
    print("""# Secondary results after the primary method failed

The [registered method](PLAN.md) failed a [dashboard regression](../check_dashboard.py)
before these applications were opened. There is no primary score. The
remaining twelve methods passed the eligibility screens. Each case has
two warmups and 24 timed calls per method, from a cold start through
materializing the full output. The Git tasks are supplemental.

Best selects among direct, flush and validate. Strong also includes indexed,
V, W and X. V is a fixed validation method. It is included as a useful
reference in the case tables, chosen for display after observing the totals.
Different programs can have very different mixes of these tasks.
""")
    print(t.DEFINITIONS)
    t.table("Split", "Python", "Cases × seeds", "Direct ms", "Single", "ms", "Best ms",
            "One strong", "ms", "Strong ms", "Lowest sum", "ms", "Highest GM")
    for g in data:
        values, totals = g["times"], g["totals"]
        one = g["single"]
        one_strong = min((m for m in bench.FIXED if m in totals), key=lambda m: (totals[m], m))
        fastest = min(totals, key=lambda m: (totals[m], m))
        by_gm = min(values, key=lambda m: (prod(values[m]), m))
        t.row(g["split"], g["version"], len(g["records"]), t.ms(totals["direct"]),
              one, t.ms(totals[one]), t.ms(sum(g["baselines"]["Best"])),
              one_strong, t.ms(totals[one_strong]), t.ms(sum(g["baselines"]["Strong"])),
              fastest, t.ms(totals[fastest]), by_gm)
    print("""
One strong is the single fixed method from the expanded set that minimizes
total time. Lowest sum and Highest GM each consider all eligible methods.
The former minimizes the sum of medians, the latter their exact product.
Small differences can result from timing noise. The individual rows show
direct, the simpler Best comparison, V, and all competitors in milliseconds.
""")


def checks():
    data = list(groups())
    for g in data:
        for i in range(len(g["records"])):
            k = g["names"]["Strong"][i]
            t.require(g["times"][k][i] <= g["baselines"]["Best"][i], "baseline nesting")
    path = bench.HERE / "streams-315-451719.json"
    for field in ("digest", "order", "clock", "label", "work", "sources", "primary"):
        x = bench.read(path)
        case = x["cases"][0]
        first = case["rounds"][0]
        if field == "digest":
            x["sha256"] = "0"*64
        elif field == "order":
            first["order"].reverse()
        elif field == "clock":
            first["ns"]["V"] = 0
        elif field == "label":
            case["name"] = "q-other"
        elif field == "work":
            case["work"]["direct"][0] -= 1
        elif field == "sources":
            x["sources"]["benchmark.py"] = "0"*64
        else:
            x["methods"][-1] = bench.REGISTERED
        if field != "digest":
            x["sha256"] = bench.checksum(x)
        try:
            bench.verify(x)
        except ValueError:
            continue
        raise AssertionError(field)
    print("Twelve recordings and seven corruptions checked.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    if cli.parse_args().check:
        return checks()
    data = list(groups())
    summary(data)
    for g in data:
        t.detail(g, "V", ("flush", "validate", "indexed", "W", "X", "A", "B", "trie", "Y", "Z"))


if __name__ == "__main__":
    main()
