"""Measure complete path maps, including Git enumeration and blob retrieval."""

import argparse
import gc
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import subprocess
from time import perf_counter_ns

from git_history import History, PINNED
from incremental import PLANS, evaluate, lines, structure
from samples import CASES, generated, index


def measure(factory, check, plans, rounds, rng):
    reference = None
    results = {p: {"ns": []} for p in plans}
    order = list(plans)
    orders = []
    for r in range(rounds + 1):
        if r:
            rng.shuffle(order)
            orders.append(order.copy())
        for plan in order:
            gc.collect()
            start = perf_counter_ns()
            report = evaluate(factory(), check, plan)
            duration = perf_counter_ns() - start
            if reference is None:
                reference = report.snapshots
            if report.snapshots != reference:
                raise AssertionError(f"Different path results in {plan}")
            if r:
                if report.stats != results[plan]["stats"]:
                    raise AssertionError("Inconsistent work counts")
                results[plan]["ns"].append(duration)
            else:
                results[plan]["stats"] = report.stats
            del report
    return dict(plans=results, order=orders)


def run(args):
    width, depth = (24, 5) if args.quick else (80, 10)
    rng = Random(args.seed)
    cases = {}
    data = dict(runtime=platform.python_implementation(), python=platform.python_version(),
                os=platform.system(), machine=platform.machine(), seed=args.seed,
                rounds=args.rounds, width=width, depth=depth, cases=cases)
    sources = [(name, index(generated(name, width, depth))) for name in CASES]
    if args.history:
        data["revisions"] = [rev.decode() for rev in PINNED]
        data["git"] = subprocess.check_output(["git", "--version"], text=True).strip()
        sources.append(("history", lambda: History(args.history)))
    for name, factory in sources:
        plans = PLANS if name == "history" else ("full", "memo", "diff")
        for check in (lines, structure):
            cases[f"{name}/{check.__name__}"] = measure(factory, check, plans, args.rounds, rng)
    return data


def show(data):
    print(f"{data['runtime']} {data['python']} on {data['os']} {data['machine']}")
    print(f"Median milliseconds over {data['rounds']} rounds, one warmup per plan")
    print(f"{'case':20} {'full':>10} {'memo':>10} {'diff_each':>10} {'diff':>10}"
          f" {'full/diff':>10} {'memo/diff':>10}")
    for case, result in data["cases"].items():
        t = {p: median(v["ns"]) / 1e6 for p, v in result["plans"].items()}
        values = " ".join(f"{t[p]:10.3f}" if p in t else f"{'-':>10}" for p in PLANS)
        print(f"{case:20} {values} {t['full']/t['diff']:10.2f} {t['memo']/t['diff']:10.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path, help="Root of a checkout with the pinned commits")
    parser.add_argument("--quick", action="store_true", help="Use smaller synthetic cases")
    parser.add_argument("--seed", type=int, default=27431)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--report", type=Path, help="Read a saved JSON run without timing")
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be positive")
    result = json.loads(args.report.read_text()) if args.report else run(args)
    if args.json:
        print(json.dumps(result, separators=(",", ":"), allow_nan=False))
    else:
        show(result)
