"""Summarize within-worker ABBA pairs and median ratios across fresh processes."""
from statistics import median

import paired as p
from sequence_report import ms, table


def describe(rows):
    ratios = [b / a for a, b in rows]
    return [ms(median(b for a, b in rows)), ms(median(a for a, b in rows)),
            f"{median(ratios):.3f}×", f"{min(ratios):.3f}×", f"{max(ratios):.3f}×",
            f"{sum(v > 1 for v in ratios)}/{len(ratios)}"]


def main():
    data = p.verify(p.t.read(p.HERE / "py313.json"))
    pairs = p.pairs(data)
    print("# The same dictionaries measured in 16 fresh interpreters\n")
    print(f"The [recording](py313.json) uses CPython {data['python']} and orjson "
          f"{p.VERSION} on {data['system']} {data['machine']}. This repeats the "
          "[original comparison](../RESULTS.md) with method A fixed. Workers "
          "are repeated measurements on one machine. Each loads both encoders. "
          "Process startup is outside the clock. See the [protocol](PLAN.md).\n")
    print("Fresh uses newly decoded dictionaries without earlier serialization. "
          "Warm encodes a set of dictionaries once before measuring the same "
          "method on the same objects. Pipeline includes decoding a prepared "
          "in-memory array with orjson.loads and dropping the input dictionaries. "
          "All three clocks keep each complete encoded reply until timing stops. "
          "Rebuilding the input from JSON can change how keys and strings are shared. "
          "The [Unicode checks](../edges/README.md) illustrate why prior use can matter.\n")
    print("For each worker, average two measurements per method per stream in "
          "balanced order. Sum those means for each group. Times below are medians "
          "in ms across workers. The ratio is the median of the paired worker ratios, "
          "which can differ from the ratio of the two medians. Values above one "
          "favor A. Wins count workers where A took less time. The primary comparison "
          "is Fresh on the test group.\n")
    cols = ["orjson ms", "A ms", "Ratio", "Min", "Max", "A wins"]
    table(["Group", "Clock", *cols],
          [[g, c, *describe(p.totals(pairs, g, c))] for g in p.GROUPS for c in p.CLOCKS])
    for group in p.GROUPS:
        print(f"## {group.capitalize()} by stream\n")
        table(["Stream", "Clock", *cols],
              [[k, clock, *describe(pairs[group, clock, k])]
               for k in sorted(data["items"][group]) for clock in p.CLOCKS])


if __name__ == "__main__":
    main()
