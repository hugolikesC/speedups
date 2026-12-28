"""Paired variation on the additional UTF-8 workloads and public exports."""
from statistics import median

import paired as p
from sequence_report import ms, table


def describe(rows, base):
    ratios = [r[base] / r["Joint"] for r in rows]
    return [base, ms(median(r[base] for r in rows)), ms(median(r["Joint"] for r in rows)),
            f"{median(ratios):.3f}×", f"{min(ratios):.3f}×", f"{max(ratios):.3f}×",
            f"{sum(v > 1 for v in ratios)}/{len(ratios)}"]


def main():
    data = p.verify(p.t.read(p.HERE / "py313.json"))
    runs = p.pairs(data)
    print("# Rechecking Joint on 18 fresh interpreters\n")
    print(f"The [original comparison](../RESULTS.md) used one process per group. The "
          f"[repeat](py313.json) measures the same records with CPython {data['python']} "
          f"and orjson {p.VERSION} on {data['system']} {data['machine']}. See the "
          "[plan](PLAN.md) for the independent process seeds, order and primary comparison. "
          "Results describe a single host.\n")
    print("Fresh starts with new dictionaries made using the standard JSON decoder. Warm calls "
          "the method once on those dictionaries before starting the clock. Pipeline includes "
          "orjson.loads on the in-memory array and disposal of the decoded inputs. All three "
          "include binding and encoding, keep every reply alive until the clock stops and "
          "exclude process startup and loading. Decoding the same bytes can change how keys "
          "and values are shared compared with the original generator.\n")
    print("Within a worker take the mean of two measurements per stream and method, then sum "
          "across the group. Times are medians of worker totals in ms. Ratios are medians "
          "of paired worker ratios and may differ from dividing the two median times. "
          "Ratios above one favor Joint. Wins require a strictly lower time. Sealed contains "
          "the ten additional streams, and documents contains four public exports. "
          "A is the implementation in release 0.16.\n")
    columns = ["Baseline", "Baseline ms", "Joint ms", "Median", "Min", "Max", "Joint wins"]
    table(["Group", "Clock", *columns],
          [[g, c, *describe(p.totals(runs, g, c), m)]
           for g in p.GROUPS for c in p.CLOCKS for m in ("orjson", "A")])
    for group in p.GROUPS:
        print(f"## {group.capitalize()} by stream\n")
        table(["Stream", "Clock", *columns],
              [[k, c, *describe(runs[group, c, k], m)]
               for k in sorted(data["items"][group]) for c in p.CLOCKS for m in ("orjson", "A")])


if __name__ == "__main__":
    main()
