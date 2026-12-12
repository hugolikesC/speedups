"""Check all library path measurements and render fresh-process medians."""
import json
from statistics import median
import sys

import trial as s

sys.path.insert(0, str(s.HERE.parents[3]))
from sequence_report import ms, table


def main():
    print("# File reuse and a smaller loader\n")
    print("Each [fresh worker](PLAN.md) produces the complete supplier basket output. "
          "The clock spans process creation through exit. All native workers in "
          "one interpreter use byte-identical prebuilt code. Copy uses a newly "
          "written file per trial. Stable uses the same file across trials. "
          "All workers start in fresh directories without package bytecode. "
          "Staging, compilation and verification are outside timing. Operating "
          "system caches may be warm. The trial cannot isolate the underlying "
          "operating system and filesystem costs.\n")
    print("Original uses the [build and load helper](../../../../../speedups/fastqueries.py). "
          "Prebuilt uses [only the loader](../../../../../speedups/prebuilt.py). "
          "Direct imports from a trusted directory. Plain recomputes the basket. "
          "Checked and Trusted use the Python package. Each of 216 launches per "
          "interpreter is checked, including one excluded warmup for every method "
          "and length. Times in ms are medians over eight scored rounds.\n")
    all_rows, comparisons = [], []
    for version in ("313", "315"):
        path = f"py{version}.json"
        data = json.loads((s.HERE / path).read_bytes())
        s.verify(data, checkout=s.HERE.parents[4])
        s.require(data["python"].startswith("3." + version[1:] + "."), "runtime")
        link = f"[{data['python']}]({path})"
        for case in data["cases"]:
            rows = [{m: ns for m, ns, _, _, _ in r} for r in case["rounds"]]
            med = {m: median(r[m] for r in rows) for m in s.METHODS}
            label = [link, f"{case['length']:,}"]
            all_rows.append([*label, *(ms(med[m]) for m in s.METHODS)])
            for a, b in (("original-stable", "prebuilt-stable"),
                         ("original-copy", "original-stable"),
                         ("prebuilt-copy", "prebuilt-stable"),
                         ("original-copy", "prebuilt-stable"),
                         ("prebuilt-stable", "direct-stable"),
                         ("checked", "prebuilt-stable"),
                         ("trusted", "prebuilt-stable"),
                         ("plain", "prebuilt-stable")):
                wins = sum(r[b] < r[a] for r in rows)
                comparisons.append([*label, a, b, f"{med[a]/med[b]:.3f}×",
                                    f"{(med[a]-med[b])/1e6:+.3f}", f"{wins}/8"])
    table(["CPython", "Updates", *s.METHODS], all_rows)
    print("## Matched differences\n")
    print("The primary comparison holds a stable file path fixed and changes "
          "only the package helper. Ratios above one and positive milliseconds "
          "saved favor the Method column. Wins count matched rounds. The "
          "original-copy to prebuilt-stable comparison changes both factors.\n")
    table(["CPython", "Updates", "Compare", "Method", "Ratio", "Saved ms", "Wins"], comparisons)


if __name__ == "__main__":
    main()
