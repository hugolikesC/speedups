"""Compare exact pure function batches in counterbalanced order, one process per run."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from math import prod
import os
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

BASE = Path(__file__).resolve().parent
ORIGINAL = BASE.parent / "universal"
ROOT = BASE.parents[1]
sys.path.insert(0, str(BASE.parent))
from balance import blocked_orders, check_balance
sys.path.insert(0, str(ROOT))
import speedups.adaptive as package

CONTROLS = ["direct", "tight", "grouped", "cached", "onepass", "bulk", "compact"]
ENTRIES = ["E", "F", "C", "K", "L", "M", "T"]
SEEDS = [149297, 864517]
HASH_SEED = "280173"
STAGES = {"development": "IJKLMNOPQ", "confirmation": "GHNO", "source": "s"}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def read(name):
    return json.loads((BASE / name).read_bytes())


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    name = "batch_" + path.parent.name + "_" + path.stem
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def candidate(k):
    return (ORIGINAL if k in ("E", "F") else BASE) / k / "candidate.py"


def fixtures(stage):
    for k in STAGES[stage]:
        if k == "s":
            yield k, ORIGINAL / "real_cases.py"
        else:
            yield k, (ORIGINAL if stage == "development" else BASE) / k / "cases.py"


def paths(stage):
    yield BASE.parent / "balance.py"
    yield from (BASE / f for f in ("measure.py", "cached.py", "R/controls.py", "Q/probe.py"))
    yield from (ORIGINAL / f for f in ("S/check.py", "baselines.py"))
    yield ROOT / "speedups/adaptive.py"
    yield from map(candidate, ENTRIES)
    if stage:
        yield BASE / "eligibility.json"
        for _, path in fixtures(stage):
            yield path


def verify_sources(stage):
    hashes = read("sources.json")
    observed = {}
    for p in paths(stage):
        rel = p.relative_to(ROOT).as_posix()
        observed[rel] = sha(p)
        require(hashes[rel] == observed[rel], "source changed " + rel)
    require(Path(package.__file__).resolve() == ROOT / "speedups/adaptive.py", "package mismatch")
    return observed


def alternatives():
    basic = load(ORIGINAL / "baselines.py")
    fast = load(BASE / "R/controls.py")
    for name in CONTROLS:
        if name == "cached":
            yield name, load(BASE / "cached.py").cached
        else:
            yield name, basic.FIXED[name] if name in basic.FIXED else getattr(fast, name)
    # The code in baselines.py imports this checkout's mapper in this process.
    require(basic.AdaptiveMap is package.AdaptiveMap, "different mapper loaded")
    yield "package", basic.adaptive
    for k in ENTRIES:
        yield k, load(candidate(k)).run


def screen():
    sources = verify_sources(None)
    suites = {"original": load(ORIGINAL / "S/check.py").audit,
              "additional": load(BASE / "Q/probe.py").audit}
    passed, failed = {}, {}
    for k, fn in alternatives():
        observations = {}
        for name, audit in suites.items():
            try:
                observations[name] = audit(fn)
                if name == "additional":
                    require(observations[name]["ok"] is True,
                            "call audit " + repr(observations[name]["failures"]))
            except Exception as exc:
                if k not in ENTRIES:
                    raise
                failed[k] = {"suite": name, "failure": type(exc).__name__ + ": " + str(exc)}
                break
        else:
            passed[k] = observations
        print(k, "PASS" if k in passed else failed[k], file=sys.stderr, flush=True)
    return {"python": platform.python_version(), "passed": passed,
            "failed": failed, "sources": sources}


def check_result(name, answer, expected, keys):
    require(type(answer) is tuple and len(answer) == 2, name + " output type")
    out, count = answer
    require(type(out) is list and out == expected and
            all(type(x) is type(y) for x, y in zip(out, expected)), name + " answers")
    require(type(count) is int and keys <= count <= len(expected), name + " calls")
    if name in ("direct", "tight"):
        require(count == len(expected), name + " direct count")
    elif name in CONTROLS and name != "cached":
        require(count == keys, name + " distinct count")


def count_separately(name, run, fn, rows, key, expected, keys):
    saved = tuple(rows)
    seen = set()
    cursor, calls = 0, 0

    def observe(x):
        nonlocal cursor, calls
        while cursor < len(saved) and saved[cursor] is not x:
            row = saved[cursor]
            require((row if key is None else key(row)) in seen, "skipped a new key")
            cursor += 1
        require(cursor < len(saved), "evaluation order or original object")
        seen.add(x if key is None else key(x))
        cursor += 1
        calls += 1
        return fn(x)

    answer = run(observe, rows, key)
    check_result(name, answer, expected, keys)
    require(len(seen) == keys and calls == answer[1], name + " observed calls")
    require(len(saved) == len(rows) and all(x is y for x, y in zip(rows, saved)),
            name + " input list mutation")


def one_case(case, methods, rng):
    name, fn, make, key = case
    rows = make()
    require(type(rows) is list and rows, "empty case")
    expected = [fn(x) for x in rows]
    keys = len(set(rows if key is None else map(key, rows)))
    for k, run in methods.items():
        new = make()
        require(new is not rows and new == rows, name + " unstable factory")
        count_separately(k, run, fn, new, key, expected, keys)
        require(new == rows, k + " changed inputs")
    rounds = []
    for timed, order in blocked_orders(methods, rng):
        results = {}
        for k in order:
            run = methods[k]
            new = make()
            start = perf_counter_ns()
            answer = run(fn, new, key)
            duration = perf_counter_ns() - start
            check_result(k, answer, expected, keys)
            require(duration > 0, "clock resolution")
            results[k] = [duration, answer[1]]
            del answer, new
        if timed:
            rounds.append({"order": order, "results": results})
    check_balance([r["order"] for r in rounds], list(methods))
    return {"name": name, "n": len(rows), "keys": keys,
            "projection": key is not None, "rounds": rounds}


def twice_median(c, method):
    values = sorted(r["results"][method][0] for r in c["rounds"])
    n = len(values)
    return values[(n-1)//2] + values[n//2]


def best(runs):
    """All numerators are common. Minimize product of doubled candidate medians."""
    eligible = runs[0]["candidates"]
    require(all(x["candidates"] == eligible for x in runs), "different candidates")
    return min(eligible, key=lambda k: (prod(twice_median(c, k) for x in runs
                                           for c in x["cases"]), k))


def selected():
    record = read("selected.json")
    runs = []
    for seed in SEEDS:
        name = f"development-{seed}.json"
        require(record["files"][name] == sha(BASE / name), "development hash")
        data = read(name)
        require(data["stage"] == "development" and data["seed"] == seed and
                data["python"].startswith("3.15."), "selection dataset")
        verify(data)
        runs.append(data)
    require(record["choice"] == best(runs), "choice mismatch")
    return record["choice"]


def verify(data):
    stage = data["stage"]
    require(stage in STAGES and data["seed"] in SEEDS and data["hash_seed"] == HASH_SEED,
            "unexpected trial")
    entries = [k for k in ENTRIES if k in read("eligibility.json")["passed"]]
    names = [*CONTROLS, "package", *entries]
    require(data["methods"] == names and data["controls"] == CONTROLS and
            data["candidates"] == entries and data["reference"] == "package", "roster")
    require(data["sources"] == verify_sources(stage), "sources")
    require(data["choice"] == (None if stage == "development" else selected()), "decision")
    count = 3 if stage == "development" else 4
    cases = data["cases"]
    require(len(cases) == len(set(c["name"] for c in cases)) == count * len(STAGES[stage]),
            "case count")
    rng = Random(data["seed"])
    for i, c in enumerate(cases):
        require(c["name"].startswith(STAGES[stage][i // count].lower()), "group order")
        require(type(c["n"]) is type(c["keys"]) is int and 0 < c["keys"] <= c["n"], "counts")
        orders = [r["order"] for r in c["rounds"]]
        require(orders == [o for t, o in blocked_orders(names, rng) if t], "order changed")
        check_balance(orders, names)
        for r in c["rounds"]:
            require(set(r["results"]) == set(names), "missing results")
            for k, (t, n) in r["results"].items():
                require(type(t) is type(n) is int and t > 0 and c["keys"] <= n <= c["n"],
                        "timing or work")
                if k in ("direct", "tight"):
                    require(n == c["n"], "direct")
                elif k in CONTROLS and k != "cached":
                    require(n == c["keys"], "control")
    return best([data])


def benchmark(stage, seed):
    require(os.environ.get("PYTHONHASHSEED") == HASH_SEED, "use PYTHONHASHSEED=280173")
    winner = None if stage == "development" else selected()
    sources = verify_sources(stage)
    roster = read("eligibility.json")
    require(roster["sources"] == verify_sources(None), "eligibility has different sources")
    methods = {k: fn for k, fn in alternatives() if k in roster["passed"]}
    rng = Random(seed)
    cases = []
    for _, path in fixtures(stage):
        for case in load(path).cases(seed):
            print(case[0], file=sys.stderr, flush=True)
            cases.append(one_case(case, methods, rng))
    data = {"stage": stage, "seed": seed, "hash_seed": HASH_SEED, "sources": sources,
            "python": platform.python_version(), "os": platform.system(),
            "machine": platform.machine(), "methods": list(methods),
            "controls": CONTROLS, "candidates": [k for k in methods if k in ENTRIES],
            "reference": "package", "choice": winner, "cases": cases}
    verify(data)
    return data


def main():
    cli = ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--eligibility", action="store_true")
    group.add_argument("--stage", choices=list(STAGES))
    group.add_argument("--verify", type=Path)
    cli.add_argument("--repeat", action="store_true")
    options = cli.parse_args()
    if options.verify:
        data = json.loads(options.verify.read_bytes())
        print("Verified", data["stage"], data["seed"], "top", verify(data))
        return
    data = screen() if options.eligibility else benchmark(options.stage, SEEDS[options.repeat])
    print(json.dumps(data, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
