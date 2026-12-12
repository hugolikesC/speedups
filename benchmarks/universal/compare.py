"""Cross-domain comparison. See README.md for design and assumptions."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from math import isclose, prod
from pathlib import Path
import platform
from random import Random
from statistics import geometric_mean, median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = HERE.parent / "holdout2" / "frozen"
sys.path.insert(0, str(FROZEN))
from baselines import FIXED, adaptive

GROUPS = {"selection": "IJKLMN", "final": "OPQ"}
IMPLEMENTATIONS = "ABCDEFGH"
SEEDS = (5284291, 3917647)
HASH_SEED = "280173"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    """Load a checked-in public entry in its own module namespace."""
    name = "_entry_" + path.parent.name + "_" + path.stem
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def check(answer, reference, distinct, name):
    require(type(answer) is tuple and len(answer) == 2, f"{name} return type")
    out, calls = answer
    require(type(out) is list and out == reference, f"{name} output mismatch")
    require(type(calls) is int and distinct <= calls <= len(out), f"{name} call count")


def counter_test(name, run, fn, items, key, reference, distinct):
    # Extra instrumentation affects timing. Keep it out of the measurements.
    calls = 0
    cursor = 0
    original = tuple(items)
    visited = set()

    def counted(x):
        nonlocal calls, cursor
        while cursor < len(original) and original[cursor] is not x:
            skipped = original[cursor] if key is None else key(original[cursor])
            require(skipped in visited, f"{name} missed a first occurrence")
            cursor += 1
        require(cursor < len(original), f"{name} nonoriginal input or call order")
        cursor += 1
        calls += 1
        visited.add(x if key is None else key(x))
        return fn(x)

    answer = run(counted, items, key)
    check(answer, reference, distinct, name)
    require(answer[1] == calls and len(visited) == distinct, f"{name} work audit")


def rotation(names, rng):
    for _ in range(2):
        cycle = list(names)
        rng.shuffle(cycle)
        yield False, cycle
    cycle = list(names)
    rng.shuffle(cycle)
    offsets = list(range(len(names)))
    rng.shuffle(offsets)
    for i in offsets:
        yield True, cycle[i:] + cycle[:i]


def measure(case, methods, rng):
    name, fn, make_items, key = case
    rows = make_items()
    require(type(rows) is list and rows, f"{name} needs a nonempty list")
    distinct = len(set(rows if key is None else map(key, rows)))
    reference = [fn(x) for x in rows]
    # Check freshness on an untimed pair. For tiny or interned values the
    # interpreter may share objects, so report reuse instead of rejecting it.
    again = make_items()
    require(again is not rows and again == rows, "unstable input")
    keys1 = rows if key is None else [key(x) for x in rows]
    keys2 = again if key is None else [key(x) for x in again]
    ids1 = {id(x) for x in keys1 if type(x) in (str, bytes) and len(x) > 1}
    shared = sum(id(x) in ids1 for x in keys2)
    checked_keys = sum(type(x) in (str, bytes) and len(x) > 1 for x in keys2)
    del again, keys1, keys2, ids1
    for method, run in methods.items():
        items = make_items()
        require(items == rows and items is not rows, f"{name} unstable input")
        counter_test(method, run, fn, items, key, reference, distinct)
        require(items == rows, f"{method} changed inputs")
    rounds = []
    for timed, order in rotation(methods, rng):
        result = {}
        for method in order:
            run = methods[method]
            items = make_items()
            start = perf_counter_ns()
            answer = run(fn, items, key)
            ns = perf_counter_ns() - start
            check(answer, reference, distinct, method)
            require(ns > 0, "clock resolution insufficient")
            result[method] = [ns, answer[1]]
            del answer, items
        if timed:
            rounds.append({"order": order, "results": result})
    return {"case": name, "size": len(rows), "keys": distinct,
            "projection": key is not None, "checked_text_keys": checked_keys,
            "shared_text_keys": shared, "rounds": rounds}


def summarize(cases, candidates):
    summary = []
    for case in cases:
        samples = case["rounds"]
        times = {k: median(r["results"][k][0] for r in samples)
                 for k in [*FIXED, *candidates]}
        best = min(FIXED, key=times.get)
        summary.append({"case": case["case"], "ns": times, "best_fixed": best})
    ranking = {}
    for method in candidates:
        ratios = [r["ns"][r["best_fixed"]] / r["ns"][method] for r in summary]
        direct = [r["ns"]["direct"] / r["ns"][method] for r in summary]
        ranking[method] = {
            "vs_best_geomean": geometric_mean(ratios),
            "vs_best_median": median(ratios), "vs_best_worst": min(ratios),
            "wins_best": sum(x > 1 for x in ratios),
            "vs_direct_geomean": geometric_mean(direct),
            "vs_direct_median": median(direct), "vs_direct_worst": min(direct),
            "wins_direct": sum(x > 1 for x in direct),
            "sum_median_ns": sum(r["ns"][method] for r in summary),
        }
    # The numerators are common to all policies. Compare the products
    # of doubled integer medians exactly, avoiding floating tie breaks.
    def key(method):
        doubled = []
        for case in cases:
            samples = sorted(r["results"][method][0] for r in case["rounds"])
            doubled.append(samples[len(samples) // 2] + samples[(len(samples) - 1) // 2])
        return prod(doubled), method

    top = min(candidates, key=key)
    return {"top": top, "policies": ranking, "cases": summary}


def verify_order(cases, methods, seed):
    rng = Random(seed)
    for case in cases:
        require(0 < case["keys"] <= case["size"], "impossible distinct count")
        require(0 <= case["shared_text_keys"] <= case["checked_text_keys"] <= case["size"],
                "impossible key counts")
        expected = [order for timed, order in rotation(methods, rng) if timed]
        require([row["order"] for row in case["rounds"]] == expected, "timing order")
        for row in case["rounds"]:
            require(set(row["results"]) == set(methods), "method omission")
            for method, (ns, calls) in row["results"].items():
                if method == "direct":
                    require(calls == case["size"], "direct work")
                if method in {"onepass", "grouped"}:
                    require(calls == case["keys"], "fixed reuse work")
                require(type(ns) is int and ns > 0, "invalid duration")
                require(type(calls) is int and case["keys"] <= calls <= case["size"],
                        "invalid evaluations")


def verify_run(data):
    cases, methods = data["cases"], data["methods"]
    split = data["split"]
    require(split in GROUPS and data["seed"] in SEEDS, "unknown run")
    require(data["hash_seed"] == HASH_SEED, "unexpected hash seed")
    require(data["sources"] == prepare(split), "unrecognized sources")
    eligible = json.loads((HERE / "eligibility.json").read_bytes())["passed"]
    require(methods == [*FIXED, *eligible], "unexpected roster")
    require(len(set(c["case"] for c in cases)) == len(cases), "duplicate workload")
    require(len(cases) == 3 * len(GROUPS[split]), "incomplete split")
    for i, case in enumerate(cases):
        require(case["case"].startswith(GROUPS[split][i // 3].lower() + "-"), "group order")
    verify_order(cases, methods, data["seed"])
    computed = summarize(cases, eligible)
    recorded = data["summary"]
    require(computed["top"] == recorded["top"], "winner discrepancy")
    require(computed["cases"] == recorded["cases"], "median discrepancy")
    require(set(recorded["policies"]) == set(eligible), "summary roster")
    for method in eligible:
        original = recorded["policies"][method]
        for k, value in computed["policies"][method].items():
            require(isclose(value, original[k], rel_tol=1e-12), "statistic mismatch")
    return computed


def report(data):
    ranking = verify_run(data)
    cases = data["cases"]
    print(data["split"], data["seed"], "highest score", ranking["top"])
    for method, r in sorted(ranking["policies"].items()):
        print(f'{method:10s} vs best {r["vs_best_geomean"]:.3f}x, '
              f'vs direct {r["vs_direct_geomean"]:.3f}x, '
              f'best wins {r["wins_best"]}/{len(cases)}, '
              f'direct wins {r["wins_direct"]}/{len(cases)}')


def prepare(split):
    hashes = json.loads((HERE / "sources.json").read_text())
    paths = [HERE / "baselines.py", HERE / "compare.py", FROZEN / "speedups/adaptive.py",
             HERE / "eligibility.json", HERE / "eligibility.py", HERE / "S/check.py",
             HERE / "R/stats.py", HERE / "seals.json"]
    paths += [HERE / k / "candidate.py" for k in IMPLEMENTATIONS]
    paths += [HERE / k / "cases.py" for k in GROUPS[split]]
    checked = {}
    for path in paths:
        rel = path.relative_to(ROOT).as_posix()
        checked[rel] = digest(path)
        require(checked[rel] == hashes[rel], f"source changed: {rel}")
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=GROUPS, default="selection")
    parser.add_argument("--repeat", action="store_true", help="second seed")
    parser.add_argument("--report", type=Path, help="audit an existing result")
    args = parser.parse_args()
    if args.report:
        report(json.loads(args.report.read_bytes()))
        return
    if os.environ.get("PYTHONHASHSEED") != HASH_SEED:
        parser.error(f"set PYTHONHASHSEED={HASH_SEED} before starting Python")
    seed = SEEDS[int(args.repeat)]
    if args.split == "final" and not (HERE / "selected.json").is_file():
        parser.error("the selection must be recorded first")
    sources = prepare(args.split)
    eligible = json.loads((HERE / "eligibility.json").read_text())["passed"]
    choices = {"adaptive": adaptive} if "adaptive" in eligible else {}
    for k in IMPLEMENTATIONS:
        if k in eligible:
            choices[k] = load(HERE / k / "candidate.py").run
    require(set(choices) == set(eligible), "inconsistent eligibility")
    if (HERE / "selected.json").is_file():
        selected = json.loads((HERE / "selected.json").read_bytes())
        require(selected["choice"] in choices, "declared method not eligible")
    methods = {**FIXED, **choices}
    rng = Random(seed)
    cases, seen = [], set()
    for k in GROUPS[args.split]:
        fixtures = list(load(HERE / k / "cases.py").cases(seed))
        require(len(fixtures) == 3, f"{k} workload count")
        for case in fixtures:
            name = case[0]
            require(name.startswith(k.lower() + "-") and name not in seen, "invalid case name")
            seen.add(name)
            print(name, file=sys.stderr, flush=True)
            cases.append(measure(case, methods, rng))
    verify_order(cases, methods, seed)
    require(sources == prepare(args.split), "source changed during run")
    out = {"split": args.split, "seed": seed, "hash_seed": HASH_SEED,
           "python": platform.python_version(), "machine": platform.machine(),
           "os": platform.system(), "methods": list(methods), "sources": sources,
           "summary": summarize(cases, choices), "cases": cases}
    verify_run(out)
    print(json.dumps(out, sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
