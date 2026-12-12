"""Render an audited Markdown table for a pair of comparison runs."""
from __future__ import annotations

import argparse
from pathlib import Path

from audit import audit, load

POLICY = {"equal": "Equal steps", "favor_first": "Steps 9 to 1",
          "timed": "Equal time", "timed_first": "Time 9 to 1"}


def checked(path):
    return audit(load(path))


def overview(results):
    print("| Run | Policy | Wins / direct | Median | Geometric mean | Sum ratio | Wins / best | Worst |")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for number, data in enumerate(results, 1):
        n = data["case_count"]
        for m, label in POLICY.items():
            row = data["policies"][m]["direct"]
            best = data["policies"][m]["best_control"]
            print(f'| {number} | {label} | {row["wins"]}/{n} | {row["median_ratio"]:.3f}× '
                  f'| {row["geomean_ratio"]:.3f}× | {row["sum_ratio"]:.3f}× '
                  f'| {best["wins"]}/{n} | {row["worst_ratio"]:.3f}× |')
    print()


def breakdown(data, number):
    print(f'## Run {number} on seed {data["seed"]}\n')
    print("Median times are in microseconds. The last column divides the direct time by the equal-time policy.\n")
    print("| Case | Direct | First | Second | Equal steps | Steps 9 to 1 | Equal time | Time 9 to 1 | Direct / equal time |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in data["cases"]:
        name = r["case"]
        display = name if data["known"] else f"[{name}]({name[0].upper()}/README.md)"
        ns = r["median_ns"]
        values = [f"{ns[k]/1000:,.2f}" for k in ["direct", *r["methods"], *POLICY]]
        ratio = ns["direct"] / ns["timed"]
        print("| " + " | ".join([display, *values, f"{ratio:.3f}×"]) + " |")
    totals = data["sum_of_medians_ns"]
    low, high = data["uncertainty"]["direct_over_timed_ci95"]["geomean_ratio"]
    print(f'\nThe sum of direct medians was {totals["direct"]/1e6:.3f} ms '
          f'and the sum for equal time was {totals["timed"]/1e6:.3f} ms. '
          f'The paired resampling interval for the geometric mean was {low:.3f}× to {high:.3f}×.\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    results = [checked(f) for f in args.files]
    if len({r["known"] for r in results}) != 1:
        parser.error("do not combine development cases with the independent runs")
    print("# Timing comparisons on independent single requests\n")
    print("The [protocol](README.md) fixes the policies and baseline. "
          "The [audit](AUDIT.md) checks medians, work, timing orders and charge bounds. "
          "The ratios compare direct execution with the listed policy. Above one favors the policy. "
          "The best control is the fastest of direct execution and the two individual generators for each case. "
          "The sum ratio divides the sums of per-case medians. It weights slow jobs more heavily.\n")
    print(" · ".join(f"[Run {i} data]({f.name})" for i, f in enumerate(args.files, 1)))
    print()
    overview(results)
    print("Timing intervals describe resampling rounds within this particular collection of tasks. "
          "The inputs are generated. These measurements cannot predict a percentage improvement for unrelated software.\n")
    for i, result in enumerate(results, 1):
        breakdown(result, i)


if __name__ == "__main__":
    main()
