"""Check and time competing procedures with four different sharing policies."""
from __future__ import annotations

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from speedups import race, timed_race

POLICIES = {"equal": (race, 1), "favor_first": (race, 9),
            "timed": (timed_race, 1), "timed_first": (timed_race, 9)}


def demand(ok, note):
    if not ok:
        raise AssertionError(note)


def checked_module(path, code):
    name = "_fixture_" + path.parent.name.replace("-", "_")
    demand(sha256(path.read_bytes()).hexdigest() == code, f"modified file: {path.name}")
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def exercise_direct(direct):
    return direct(), None


def check_yields(factory):
    iterator = factory()
    calls = 0
    while True:
        calls += 1
        try:
            value = next(iterator)
        except StopIteration as answer:
            return answer.value, calls
        demand(value is None, "expected empty checkpoint")


def alone(factory):
    iterator = factory()
    calls = 0
    while True:
        calls += 1
        try:
            next(iterator)
        except StopIteration as answer:
            return answer.value, calls


def compete(factories, method):
    scheduler, weight = POLICIES[method]
    outcome = scheduler(factories, weights={next(iter(factories)): weight})
    return outcome.value, outcome


def record(method, result, first, second, isolated):
    if method == "direct":
        return None
    if method not in POLICIES:
        demand(isolated[method] == result, "nonrepeatable work")
        return result
    ordered = [first, second]
    counts = dict(result.counts)
    demand(result.winner in counts, "wrong name")
    for k in ordered:
        demand(0 <= counts[k] <= isolated[k], "wrong count")
        demand((counts[k] == isolated[k]) == (result.winner == k), "winner mismatch")
    values = {"winner": result.winner, "steps": counts}
    scheduler, w = POLICIES[method]
    if scheduler is race:
        a, b = isolated[first], isolated[second]
        demand(result.total == min(a + (a - 1) // w, b * (w + 1)), "step formula")
    else:
        c, m = dict(result.charged_ns), dict(result.largest_turn_ns)
        demand(c[first] <= w * c[second] + m[first], "first charge")
        demand(w * c[second] <= c[first] + w * m[second], "second charge")
        values.update(charged_ns=c, largest_ns=m)
    return values


def experiment(case, rng, repetitions):
    label, direct, factories = case
    first, second = factories
    expected = direct()
    functions = {"direct": lambda: exercise_direct(direct)}
    isolated = {}
    for name, factory in factories.items():
        demand(name not in POLICIES and name != "direct", "reserved label")
        functions[name] = lambda factory=factory: alone(factory)
        answer, calls = check_yields(factory)
        demand(type(answer) is type(expected) and answer == expected, "fixture result")
        isolated[name] = calls
    for name in POLICIES:
        functions[name] = lambda name=name: compete(factories, name)

    rounds = []
    for cycle in range(repetitions):
        order = list(functions)
        rng.shuffle(order)
        offsets = list(range(len(order)))
        rng.shuffle(offsets)
        if cycle == 0:
            offsets = [0, 1] + offsets
        for i, shift in enumerate(offsets):
            current = order[shift:] + order[:shift]
            row = {}
            for name in current:
                call = functions[name]
                start = perf_counter_ns()
                answer, result = call()
                ns = perf_counter_ns() - start
                demand(type(answer) is type(expected) and answer == expected, label + " " + name)
                work = record(name, result, first, second, isolated)
                row[name] = [ns, work]
                del answer, result, work
            if cycle or i >= 2:
                rounds.append({"order": current, "row": row})
    times = {m: median(t["row"][m][0] for t in rounds) for m in functions}
    return {"case": label, "methods": list(factories), "isolated": isolated,
            "median_ns": times, "rounds": rounds}


def display(report):
    print("Case | Plain µs | First | Second | Equal | 9 to 1 | Time | Time 9 to 1")
    print("---|---:|---:|---:|---:|---:|---:|---:")
    for row in report["cases"]:
        ns = row["median_ns"]
        labels = ["direct", *row["methods"], *POLICIES]
        print(" | ".join([row["case"], *[f"{ns[m]/1000:,.2f}" for m in labels]]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report", type=Path)
    p.add_argument("--known", action="store_true", help="reuse the earlier eight cases only")
    p.add_argument("--repeat", action="store_true", help="use the second predefined seed")
    args = p.parse_args()
    if args.report:
        display(json.loads(args.report.read_bytes()))
        return
    plan = json.loads((HERE / "plan.json").read_bytes())
    runner = sha256(Path(__file__).read_bytes()).hexdigest()
    demand(runner == plan["runner"], "the measurement script changed")
    code = sha256((ROOT / "speedups/race.py").read_bytes()).hexdigest()
    demand(code == plan["scheduler"], "the scheduler changed")
    seed = plan["seeds"][int(args.repeat)]
    rng = Random(seed)
    results = []
    if args.known:
        module = checked_module(HERE.parent / "race/fixtures.py", plan["known"])
        results.extend(experiment(case, rng, plan["cycles"]) for case in module.cases())
    else:
        files = json.loads((HERE / "sources.json").read_bytes())
        for k in plan["groups"]:
            module = checked_module(HERE / k / "fixtures.py", files[k])
            cases = list(module.cases(seed))
            demand(len(cases) == 3, "fixture count")
            for case in cases:
                demand(case[0].startswith(k.lower() + "-"), "case name")
                print(case[0], file=sys.stderr, flush=True)
                results.append(experiment(case, rng, plan["cycles"]))
    names = {c["case"] for c in results}
    demand(len(names) == len(results), "duplicate case")
    out = {"python": platform.python_version(), "os": platform.system(),
           "machine": platform.machine(), "seed": seed, "scheduler": code, "runner": runner,
           "known": args.known, "cycles": plan["cycles"], "cases": results}
    print(json.dumps(out, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
