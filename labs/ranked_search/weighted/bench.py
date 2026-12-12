#!/usr/bin/env python3
"""Time deterministic planning and isolated expected-factor solvers separately."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
from itertools import accumulate
import json
from math import ceil
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
SEED = 820529
ROTATIONS = 4
PLANNERS = ("protect", "protect_fast", "helpers", "plan", "prepare", "prepared")
SOLVERS = ("jump", "binary")
SHARP = (2, 8, 32, 128, 512)
CASES = ("archive", "ascending-128", "opposite-128") + tuple(f"sharp-{n}" for n in SHARP)


def require(ok, what):
    if not ok:
        raise AssertionError(what)


def digest(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def rotations(names, phase):
    rng = Random(SEED+phase)
    for _ in range(ROTATIONS):
        order = list(names)
        rng.shuffle(order)
        for i in range(len(names)):
            yield order[i:]+order[:i]


def exercise(methods, phase, timed):
    # First untimed pass records complete outputs for per-call verification.
    reference = {m: fn() for m, fn in methods.items()}
    trials = []
    if timed:
        for m in reversed(methods):
            require(methods[m]() == reference[m], "warm-up mismatch")
        for order in rotations(methods, phase):
            samples = {}
            for m in order:
                run = methods[m]
                start = perf_counter_ns()
                result = run()
                samples[m] = perf_counter_ns()-start
                require(result == reference[m], f"inconsistent answer from {m}")
                del result
            trials.append(dict(order=order, ns=samples))
    return reference, trials


def planning(p, orders, cap, guarded, fast_planner, module, timed):
    family = module.prepare(p, orders)

    def full():
        obj = guarded.protect(p, orders, cap)
        return obj.deterministic, obj.order

    def alternative():
        obj = fast_planner.protect_fast(p, orders, cap)
        return obj.deterministic, obj.order

    def helpers():
        costs, fav, f, d, a = guarded._data(p, orders, cap)
        ranked = sorted(range(len(costs)), key=d.__getitem__)
        beta = guarded._fixed(costs, fav, f, ranked, d, a)
        ac, bc = a.numerator*beta.denominator, a.denominator*beta.numerator
        return beta, tuple(i for i, _ in guarded._ordered(fav, f, ranked, d, ac, bc))

    methods = dict(protect=full, protect_fast=alternative, helpers=helpers,
                   plan=lambda: module.plan(p, orders, cap),
                   prepare=lambda: module.prepare(p, orders),
                   prepared=lambda: family.plan(cap))
    require(tuple(methods) == PLANNERS, "planner roster")
    references, runs = exercise(methods, 0, timed)
    for m, result in references.items():
        answer = references["protect"]
        require(result == (family if m == "prepare" else answer), f"wrong output from {m}")
    return dict(rows=len(p), orders=len(orders), cap=str(cap), factor=str(answer[0]),
                ids=list(answer[1]), trials=runs)


def expected_inputs(p, orders, cap, guarded):
    ids = tuple(range(128))
    cases = [
        ("archive", p, orders, cap),
        ("ascending-128", (1,)*128, (ids,), F(11, 10)),
        ("opposite-128", (1,)*128, (ids, ids[::-1]), F(11, 10)),
    ]
    for n in SHARP:
        ids = tuple(range(n))
        rotations_ = tuple(ids[j:]+ids[:j] for j in ids)
        cases.append((f"sharp-{n}", (1, 1, *(5*4**j for j in range(n-2))),
                      rotations_, F(29, 20)))
    for label, costs, family, alpha in cases:
        weights, fav, f, d, a = guarded._data(costs, family, alpha)
        ranked = tuple(sorted(range(len(weights)), key=d.__getitem__))
        if label.startswith("sharp-"):
            require(d == weights and f == tuple(accumulate(weights)), "sharp fixture")
        yield label, (weights, fav, f, ranked, d, a)


def isolated(label, args, guarded, fast, phase, timed):
    methods = {"jump": lambda: guarded._expected(*args), "binary": lambda: fast.expected(*args)}
    answers, trials = exercise(methods, phase, timed)
    p, _, f, _, d, a = args
    beta = answers["jump"][0]
    limits = [min(a*x, beta*y) for x, y in zip(f, d)]
    for method, (factor, witness, scans) in answers.items():
        require(beta == factor and scans >= 1, f"wrong factor or scan count from {method}")
        require(len(witness) == len(set(witness)) > 0, "empty or repeated witness")
        require(any(beta*d[i] <= a*f[i] for i in witness), "missing best-side witness")
        lhs = 2*sum(p[i]*limits[i] for i in witness)
        rhs = sum(p[i] for i in witness)**2 + sum(p[i]**2 for i in witness)
        require(lhs == rhs, f"invalid witness from {method}")
    # Feasibility follows by checking every effective deadline prefix.
    weight = area = 0
    for i in sorted(range(len(p)), key=limits.__getitem__):
        weight += p[i]
        area += p[i]*(limits[i]-weight)
        require(area >= 0, "infeasible factor")
    if label.startswith("sharp-"):
        require(beta == F(31, 20) and answers["jump"][2] == len(p)+1, "sharp case changed")
    return dict(label=label, rows=len(p), cap=str(a), factor=str(beta),
                scans={m: a[2] for m, a in answers.items()}, trials=trials)


def run(repo, timed):
    source = repo.resolve()/"labs/ranked_search/weighted"
    archive = repo.resolve()/"benchmarks/weighted-search"
    sys.path[:0] = [str(HERE), str(source), str(archive)]
    import fast
    import fixture
    import guarded
    import order_only
    import planners
    import weighted

    data = fixture.load()
    p = tuple(data["costs"])
    names = ["natural"] + [m for m in data["orders"] if m != "natural"]
    orders = tuple(tuple(data["orders"][m]) for m in names)
    cap = F(11, 10)
    saved = archive/"time/result.json"
    prior = json.loads(saved.read_bytes())
    plans = planning(p, orders, cap, guarded, planners, order_only, timed)
    require(plans["ids"] == prior["data"]["orders"]["guarded"]
            and plans["factor"] == prior["data"]["factor"]
            and plans["cap"] == prior["data"]["cap"], "different archive order")
    context = {m: median(t["ns"][m] for t in prior["sweeps"]) for m in ("natural", "guarded")}
    context["old_setup"] = median(t["ns"]["guarded"] for t in prior["setup"])
    context["sha256"] = digest(saved)
    cases = [isolated(label, args, guarded, fast, i, timed)
             for i, (label, args) in enumerate(expected_inputs(p, orders, cap, guarded), 1)]
    require(tuple(c["label"] for c in cases) == CASES, "solver roster")
    files = [Path(m.__file__) for m in (guarded, weighted, fast, planners, order_only)]
    files.extend([HERE/"bench.py", HERE/"ORDER_ONLY.md"])
    return dict(python=platform.python_version(), system=platform.system(),
                machine=platform.machine(), seed=SEED, rotations=ROTATIONS,
                fixture=fixture.FIXTURE_SHA256, source={p.name: digest(p) for p in files},
                prior_ns=context, planning=plans, isolated=cases)


def medians(item, names, phase):
    runs = item["trials"]
    schedule = list(rotations(names, phase))
    require(len(runs) == len(schedule), "trial count")
    for trial, order in zip(runs, schedule):
        require(trial["order"] == order and set(trial["ns"]) == set(names), "method order")
        require(all(type(x) is int and x > 0 for x in trial["ns"].values()), "invalid timing")
    return {m: median(r["ns"][m] for r in runs) for m in names}


def report(data):
    require(data["seed"] == SEED and data["rotations"] == ROTATIONS, "design changed")
    item = data["planning"]
    elapsed = medians(item, PLANNERS, 0)
    warm = data["prior_ns"]
    saving = warm["natural"]-warm["guarded"]
    print("# Order planning and isolated expected-factor timings\n")
    print(f"Python {data['python']}, {data['system']} {data['machine']}. "
          f"The [protocol](ORDER_ONLY.md) measures medians of {len(item['trials'])} complete "
          f"calls on the {item['rows']}-file priority fixture. Every complete method returned "
          f"the same order and deterministic factor {item['factor']} at cap {item['cap']}.\n")
    print("Operation | Wall µs | Full / method | Illustrative sweeps")
    print("---|---:|---:|---:")
    for m in PLANNERS:
        whole = m not in ("prepare", "prepared")
        speed = f"{elapsed['protect']/elapsed[m]:.2f}×" if whole else "—"
        count = ceil(elapsed[m]/saving) if whole and saving > 0 else "—"
        print(f"{m} | {elapsed[m]/1000:,.2f} | {speed} | {count}")
    print(f"\nThe sweep estimates divide the present planner cost by a {saving/1e3:.3f} µs "
          "difference from the earlier warm search experiment. They exclude tuple installation "
          "and assume unchanged savings. Preparation and subsequent cap requests are separate "
          "operations. The helper baseline reuses the original fixed scan and event merge.\n")
    print("## Factor and witness only\n")
    print("Both routines receive the same validated and ranked inputs. Timings include their "
          "own internal sorting, all feasibility work and witness creation. The ratio divides "
          "jump time by binary time. Values above one favor the binary solver. "
          "Each median uses eight calls.\n")
    print("Input | Jump scans | Binary scans | Jump µs | Binary µs | Ratio | Binary wins")
    print("---|---:|---:|---:|---:|---:|---:")
    require(tuple(c["label"] for c in data["isolated"]) == CASES, "case mismatch")
    for i, case in enumerate(data["isolated"], 1):
        t = medians(case, SOLVERS, i)
        scans = case["scans"]
        wins = sum(r["ns"]["jump"] > r["ns"]["binary"] for r in case["trials"])
        print(f"{case['label']} | {scans['jump']} | {scans['binary']} | "
              f"{t['jump']/1e3:,.2f} | {t['binary']/1e3:,.2f} | "
              f"{t['jump']/t['binary']:.3f}× | {wins}/{len(case['trials'])}")
    print("\nThe sharp family deliberately requires one more jump scan than its job count. "
          "Its costs grow exponentially. This is a stress test. A scan can exit early, "
          "and fewer scans need not reduce elapsed time.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=HERE.parents[2])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--report", type=Path)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--json", action="store_true")
    opts = parser.parse_args()
    if opts.report:
        report(json.loads(opts.report.read_bytes()))
        return
    data = run(opts.repo, not opts.check)
    if opts.check:
        print("PASS archived order, both full planners and", len(data["isolated"]),
              "isolated solver pairs")
    elif opts.json:
        print(json.dumps(data, sort_keys=True, allow_nan=False))
    else:
        report(data)


if __name__ == "__main__":
    main()
