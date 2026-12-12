#!/usr/bin/env python3
"""Verify recorded orders, medians and counts, then compare to the best Python mode."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median

from bench import CASES, NAMES, SEED, fixture


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check(record):
    for name in ("native_batch.c", "build.py", "bench.py"):
        expected = sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
        require(record["sha256"][name] == expected, f"source changed: {name}")
    cycles = record["cycles"]
    require(record["seed"] == SEED and cycles > 0, "invalid settings")
    require(len(record["cases"]) == len(CASES), "missing case")
    for case, (label, n, distinct) in zip(record["cases"], CASES):
        require((case["label"], case["rows"], case["distinct"]) == (label, n, distinct),
                "case changed")
        _, projection, _, signature = fixture(label, n, distinct)
        require(case["id_sha256"] == signature, "input order changed")
        methods = set(NAMES)
        if projection:
            methods.remove("cache")
        trials = case["trials"]
        require(len(trials) == len(methods)*cycles, "unbalanced sample size")
        for run in [case["first"]] + trials:
            require(set(run["ns"]) == methods and Counter(run["order"]) == Counter(methods),
                    "missing or repeated method")
        for j in range(len(methods)):
            require(Counter(t["order"][j] for t in trials) == {m: cycles for m in methods},
                    "unbalanced order")
        require(set(case["medians_ns"]) == methods, "median table incomplete")
        for m in methods:
            count = case["counts"][m]
            memo = m not in ("comp", "map", "direct")
            require(count["fn"] == (distinct if memo else n), "wrong function count")
            require(count["key"] == (n if projection and memo else 0), "wrong key count")
            for metric in ("wall", "cpu"):
                midpoint = median(r["ns"][m][metric] for r in trials)
                require(midpoint == case["medians_ns"][m][metric], "median mismatch")


def report(record):
    setup = record["setup"]["total_ns"]
    print(f"CPython {record['python']}, setup {setup/1e6:.1f} ms")
    print("Case | Python winner | Direct ratio | Reuse ratio | Reuse wins | Setup in batches")
    print("---|---|---:|---:|---:|---:")
    for case in record["cases"]:
        t = {m: x["wall"] for m, x in case["medians_ns"].items()}
        best = min(set(t)-{"reuse", "direct"}, key=lambda m: (t[m], m))
        saved = t[best] - t["reuse"]
        wins = sum(r["ns"][best]["wall"] > r["ns"]["reuse"]["wall"] for r in case["trials"])
        count = ceil(setup/saved) if saved > 0 else "—"
        print(f"{case['label']} | {best} | {t[best]/t['direct']:.3f} | "
              f"{t[best]/t['reuse']:.3f} | {wins}/{len(case['trials'])} | {count}")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path, nargs="+")
    for path in parser.parse_args().records:
        record = json.loads(path.read_bytes())
        check(record)
        report(record)


if __name__ == "__main__":
    main()
