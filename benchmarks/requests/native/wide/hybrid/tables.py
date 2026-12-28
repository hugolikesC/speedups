"""Verify the eight local records and write the complete Markdown report to stdout."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import study
from study import METHODS, NATIVE, t
from sequence_report import table


def medians(case):
    """Twice each median in ns, excluding the initial pass. Comparisons stay integral."""
    rows = case["rounds"][1:]
    return {m: sum(sorted(row["ns"][m] for row in rows)[3:5]) for m in METHODS}


def records():
    for stage in study.ARCHIVE:
        first = None
        for version in study.VERSIONS:
            filename = f"{stage}-{version}.json"
            record = study.verify(t.read(HERE / filename))
            t.need(record["stage"] == stage and record["python"].startswith("3." + version[1:] + "."),
                   filename)
            info = {key: row["info"] for key, row in record["cases"].items()}
            signature = t.wire((info, record["sources"]))
            t.need(first is None or first == signature, (stage, "different applications or counts"))
            first = signature
            yield filename, record, info


def contrast(rows, base):
    hybrid = sum(r["Hybrid"] for r in rows)
    other = sum(r[base] for r in rows)
    wins = sum(r["Hybrid"] < r[base] for r in rows)
    losses = sum(r["Hybrid"] > r[base] for r in rows)
    ratios = [r[base] / r["Hybrid"] for r in rows]
    return [base, f"{other/hybrid:.4f}×", wins, len(rows) - wins - losses, losses,
            f"{min(ratios):.4f}×", f"{max(ratios):.4f}×"]


def ns(twice):
    return f"{twice // 2:,}" + (".5" if twice % 2 else "")


def render(entries):
    totals, contrasts, losses, calls, details, builds = [], [], [], [], [], []
    for filename, data, info in entries:
        stage, runtime = data["stage"], data["python"]
        label = f"[{runtime}]({filename})"
        rows = {k: medians(row) for k, row in data["cases"].items()}
        totals.append([stage, label, len(rows), *(f"{sum(r[m] for r in rows.values()) / 2e6:,.4f}"
                                                  for m in METHODS)])
        if runtime.startswith("3.13."):
            calls.append([stage, *(f"{sum(i['calls'][m] for i in info.values()):,}" for m in METHODS)])
        for base in METHODS:
            if base != "Hybrid":
                contrasts.append([stage, runtime, *contrast(rows.values(), base)])
        for key, row in sorted(rows.items()):
            details.append([stage, runtime, key, *(ns(row[m]) for m in METHODS)])
            faster = [f"{m} by {ns(row['Hybrid'] - row[m])}" for m in METHODS if row[m] < row["Hybrid"]]
            if faster:
                losses.append([stage, runtime, key, ns(row["Hybrid"]), " · ".join(faster)])
        for method in NATIVE:
            b = data["builds"][method]
            builds.append([stage, runtime, method, f"{b['build_ns']/1e6:,.3f}", f"{b['load_ns']/1e6:,.3f}"])

    print("# Hybrid on known wide-query applications\n")
    print("This [follow-up](STUDY.md) uses previously published cases. The historical group names "
          "include test and sealed. All four groups were known before Hybrid. Each timing includes "
          "a fresh engine, every ordered response and release. One warm pass is excluded. The eight "
          "scored rounds balance positions and ordered neighbors within each stream.\n")
    print("Control is application-specific on test, project and sealed. Development combines checked "
          "Python on 24 streams with direct application code on 26. Individual programs have different "
          "costs and some repeat with another seed. Sums weight longer jobs more heavily.\n")
    print("## Sums of per-stream medians in milliseconds\n")
    table(["Group", "CPython", "Streams", *METHODS], totals)
    print("## Hybrid against each alternative\n")
    print("The ratio divides the baseline sum by the Hybrid sum. Values above one favor Hybrid. "
          "Min and max are individual stream ratios in the same direction. Strict counts use "
          "unrounded times.\n")
    table(["Group", "CPython", "Baseline", "Ratio", "Wins", "Ties", "Losses", "Min", "Max"], contrasts)
    print("## Every stream where another method was faster\n")
    print("Each row lists every faster method and the exact difference in median nanoseconds.\n")
    if losses:
        table(["Group", "CPython", "Stream", "Hybrid ns", "Faster by (ns)"], losses)
    else:
        print("No strictly faster methods in these records.\n")
    print("## Calculation calls outside timing\n")
    print("Counts include nested calculations and agree across runtimes. Hybrid must match E in "
          "ordered calls per frame when collecting or replaying. Control can do its own work without "
          "invoking the supplied function. Counts alone do not predict elapsed time.\n")
    table(["Group", *METHODS], calls)
    print("## Per-stream medians in nanoseconds\n")
    table(["Group", "CPython", "Stream", *METHODS], details)
    print("## Separate compilation and loading costs\n")
    table(["Group", "CPython", "Method", "Build ms", "Load ms"], builds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="render all groups (the default)")
    parser.parse_args()
    render(records())
