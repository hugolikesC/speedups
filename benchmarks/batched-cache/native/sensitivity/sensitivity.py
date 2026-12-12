"""Recompute paired application sensitivity from saved native runs."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

VERSIONS = {"310": "3.10.22", "313": "3.13.18", "315": "3.15.3"}
CAPACITIES = (16, 64)
SEEDS = (131047, 700823)
METHODS = ("flat", "chain")
APPS = (
    "g-receipts", "g-restock", "i-highlights", "i-pages", "j-billing", "j-parcels",
    "k-catalog-swatch", "k-click-duration", "l-index-ruler", "l-visit-labels",
    "m-parcel-sort", "m-transfer-windows",
)


def twice_median(values):
    ns = sorted(values)
    if not ns or any(type(t) is not int or t <= 0 for t in ns):
        raise ValueError("expected positive integer nanoseconds")
    return ns[(len(ns) - 1) // 2] + ns[len(ns) // 2]


def read(folder, k, tag, seed):
    stage = f"apps-{k}"
    path = folder / f"{stage}-{tag}-{seed}.json"
    run = json.loads(path.read_bytes())
    if (run["implementation"], run["python"], run["stage"], run["seed"]) != (
            "CPython", VERSIONS[tag], stage, seed):
        raise ValueError(f"{path.name} has inconsistent run labels")
    needed = ("lru", *METHODS)
    if not set(needed).issubset(run["methods"]):
        raise ValueError(f"{path.name} needs LRU and both native methods")
    if sorted(case["name"] for case in run["cases"]) != list(APPS):
        raise ValueError(f"{path.name} has missing, duplicate or unexpected applications")
    return {case["name"]: {
        key: twice_median(r["ns"][key] for r in case["rounds"]) for key in needed
    } for case in run["cases"]}


def compare(pair, method):
    """Return full ratio, two (ratio, omitted name) pairs, and strict win count."""
    per_app = {}
    wins = 0
    for name in APPS:
        samples = [(run[name]["lru"], run[name][method]) for run in pair]
        wins += all(x > y for x, y in samples)
        per_app[name] = tuple(map(sum, zip(*samples)))
    base, test = map(sum, zip(*per_app.values()))
    omitted = {name: Fraction(base - x, test - y) for name, (x, y) in per_app.items()}
    low = min(omitted, key=omitted.get)
    high = max(omitted, key=omitted.get)
    return Fraction(base, test), (omitted[low], low), (omitted[high], high), wins


def report(folder):
    lines = [
        "| K | CPython | Method | LRU / method | Low (omitted) | High (omitted) | Both-seed wins |",
        "|---:|:---|:---|---:|:---|:---|---:|",
    ]
    for k in CAPACITIES:
        for tag, version in VERSIONS.items():
            pair = [read(folder, k, tag, seed) for seed in SEEDS]
            for method in METHODS:
                full, (lo, a), (hi, b), wins = compare(pair, method)
                lines.append(f"| {k} | {version} | {method} | {float(full):.5f} | "
                             f"{float(lo):.5f} ({a}) | {float(hi):.5f} ({b}) | "
                             f"{wins}/{len(APPS)} |")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=Path(__file__).resolve().parent.parent,
                        help="directory with apps-*.json, defaulting to the native study folder")
    args = parser.parse_args()
    try:
        print(report(args.folder))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(f"invalid recording or incomplete series ({exc})")
