"""Independently recompute statistics and paired intervals from a timing file."""
from __future__ import annotations

import argparse
import json
from math import isclose
from pathlib import Path
import sys

from compare import FIXED, HERE, load, require, summarize, verify_run


def analyze(data):
    methods = data["methods"]
    verify_run(data)
    candidates = [m for m in methods if m not in FIXED]
    samples = {
        c["case"]: {
            m: [r["results"][m][0] for r in c["rounds"]] for m in methods
        } for c in data["cases"]
    }
    require(len(samples) == len(data["cases"]), "case names must be unique")
    own = summarize(data["cases"], candidates)
    independent = load(HERE / "R/stats.py").summarize(samples, list(FIXED), candidates)
    for method in candidates:
        values = independent["candidates"][method]
        for comparison in (own, data["summary"]):
            original = comparison["policies"][method]
            for ref, key in (("best_per_case", "best"), ("direct", "direct")):
                row = values[ref]
                for metric in ("geomean", "median", "worst"):
                    require(isclose(row[metric + "_ratio"], original[f"vs_{key}_{metric}"],
                                    rel_tol=1e-12), "ratio discrepancy")
                require(row["wins"] == original["wins_" + key], "different win count")
            require(original["sum_median_ns"] == independent["sum_of_medians_ns"][method],
                    "sum of medians discrepancy")
    require(own["top"] == data["summary"]["top"], "ranking discrepancy")
    return independent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    data = json.loads(args.raw.read_bytes())
    stats = analyze(data)
    if args.json:
        print(json.dumps(stats, allow_nan=False, separators=(",", ":")))
        return
    print("Policy | vs best | vs direct | Wins over best | Wins over direct | Worst vs best")
    print("---|---:|---:|---:|---:|---:")
    for method, estimates in stats["candidates"].items():
        baseline = estimates["best_per_case"]
        direct = estimates["direct"]
        print(f'{method} | {baseline["geomean_ratio"]:.3f}× | {direct["geomean_ratio"]:.3f}× | '
              f'{baseline["wins"]} | {direct["wins"]} | {baseline["worst_ratio"]:.3f}×')
    print("Cases", stats["case_count"], "Highest score", data["summary"]["top"], file=sys.stderr)


if __name__ == "__main__":
    main()
