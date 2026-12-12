"""Compare bounded batch memoization with the standard library on complete streams."""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

import check
from check import CANDIDATES, HERE, load, require
from controls import CONTROLS

sys.path[:0] = [str(HERE.parent), str(HERE.parent / "changes")]
from balance import blocked_orders, check_balance
import tables as t

SEEDS = (131047, 700823)
CAPS = (16, 64)
STAGES = {"apps": "GIJKLM", "source": "N"}
HASH_SEED = "280173"
SIMPLE = ("direct", "lru", "ordered")
FOCUS = "scratch"


def read(path):
    return json.loads((HERE / path).read_bytes(), object_pairs_hook=t.unique,
                      parse_constant=t.nonfinite)


def sources():
    names = ["PLAN.md", "AUDIT.md", "primary.json", "controls.py", "check.py", "measure.py",
             "../balance.py", "../changes/tables.py", "H/probe.py", "P/probe.py", "S/audit.py"]
    names += [k + "/candidate.py" for k in CANDIDATES]
    names += [k + "/cases.py" for stage in STAGES.values() for k in stage]
    files = {name: sha256((HERE / name).read_bytes()).hexdigest() for name in names}
    require(read("primary.json").items() <= files.items(), "primary definition changed")
    return files


def signature(data):
    raw = {k: v for k, v in data.items() if k != "sha256"}
    return sha256(json.dumps(raw, sort_keys=True, allow_nan=False,
                             separators=(",", ":")).encode()).hexdigest()


def screen():
    pins = sources()
    probes = {key: load(key + "/probe.py").audit for key in "HP"}
    passed, failed = {}, {}
    for name, run in check.methods().items():
        tests = {"common": lambda fn: check.audit(fn, name)}
        if name != "direct":
            tests.update(probes)
        results = {}
        for kind, audit in tests.items():
            try:
                stats = audit(run)
                require(type(stats) is dict and stats.get("ok") is True, "unsuccessful audit")
                results[kind] = stats
            except Exception as exc:
                if name in SIMPLE:
                    raise
                failed[name] = {"test": kind, "error": type(exc).__name__ + ": " + str(exc)}
                break
        else:
            passed[name] = results
        print(name, failed.get(name, "passed"), file=sys.stderr)
    return dict(python=platform.python_version(), passed=passed, failed=failed, sources=pins)


def roster():
    pins = sources()
    require(read("sources.json") == pins, "changed input, method or runner")
    names = [*CONTROLS, *CANDIDATES]
    admitted = names.copy()
    for tag, version in t.VERSIONS.items():
        audit = read(f"eligibility-{tag}.json")
        require(audit["python"] == version and audit["sources"] == pins, "audit version")
        passed, failed = audit["passed"], audit["failed"]
        require(not (passed.keys() & failed.keys()) and passed.keys() | failed.keys() == set(names),
                "missing screen")
        require(all(key in passed for key in SIMPLE), "missing control")
        for key, tests in passed.items():
            require(set(tests) == ({"common"} if key == "direct" else {"common", "H", "P"})
                    and all(test["ok"] is True for test in tests.values()), "failed screen")
        admitted = [key for key in admitted if key in passed]
    require(FOCUS in admitted, "primary method failed, no replacement")
    return admitted


def inputs(stage, seed):
    for k in STAGES[stage]:
        pair = list(load(k + "/cases.py").cases(seed))
        require(len(pair) == 2, "application count")
        for case in pair:
            require(case[0].startswith(k.lower() + "-"), "application name")
            yield case


def fingerprint(batches, truth):
    """Length-prefix names and type-tag every answer, including arbitrary bytes."""
    h = sha256()

    def add(b):
        h.update(len(b).to_bytes(8, "big"))
        h.update(b)

    for row, answers in zip(batches, truth, strict=True):
        h.update(len(row).to_bytes(8, "big"))
        for q, value in zip(row, answers, strict=True):
            add(q.encode("utf-8", "surrogatepass"))
            add(type(value).__name__.encode())
            if type(value) is int:
                add(hex(value).encode())
            elif type(value) is str:
                add(value.encode("utf-8", "surrogatepass"))
            elif type(value) is bytes:
                add(value)
            else:
                require(value is None, "invalid answer")
                add(b"")
    return h.hexdigest()


def one(case, runners, rng, k):
    name, fn, batches = case
    truth = check.expected(fn, batches)
    saved = deepcopy(batches)
    work = {key: check.inspect(key, run, fn, batches, k, truth)
            for key, run in runners.items()}
    require(batches == saved, "changed inputs")
    rounds = []
    for timed, order in blocked_orders(runners, rng):
        ns = {}
        for key in order:
            run = runners[key]
            start = perf_counter_ns()
            result = list(run(fn, iter(batches), k))
            elapsed = perf_counter_ns() - start
            require(elapsed > 0 and batches == saved, "clock or input mutation")
            require(len(result) == len(truth) == len(set(map(id, result)))
                    and all(check.same(x, y) for x, y in zip(result, truth)),
                    f"wrong answer or aliased list in {name} by {key}")
            ns[key] = elapsed
            del result
        if timed:
            rounds.append(dict(order=order, ns=ns))
    return dict(name=name, frames=len(batches), outputs=sum(map(len, truth)),
                answer_sha256=fingerprint(batches, truth), work=work, rounds=rounds)


def verify(data, replay=False):
    stage, size = data["stage"].split("-")
    k = int(size)
    seed = data["seed"]
    require(stage in STAGES and k in CAPS and size == str(k) and seed in SEEDS, "stage")
    require(data["hash_seed"] == HASH_SEED and data["implementation"] == "CPython", "runtime")
    require(data["sha256"] == signature(data), "record digest")
    names = roster()
    require(data["methods"] == names and data["sources"] == sources(), "stale result")
    require(load("S/audit.py").verify(data) is True, "independent timing audit")
    require(len(data["cases"]) == len(STAGES[stage])*2, "workload count")
    rng = Random(seed)
    for i, c in enumerate(data["cases"]):
        require(c["name"].startswith(STAGES[stage][i//2].lower() + "-"), "workload order")
        digest = c["answer_sha256"]
        require(len(digest) == 64 and all(x in "0123456789abcdef" for x in digest), "fingerprint")
        w = c["work"]
        require(w["ordered"] == w["lru"] and all(w[FOCUS][0] <= v[0] for v in w.values()),
                "work outside bounds")
        orders = [trial["order"] for trial in c["rounds"]]
        require(orders == [row for timed, row in blocked_orders(names, rng) if timed], "order")
        check_balance(orders, names)
    if replay:
        runners = check.methods()
        for c, (name, fn, batches) in zip(data["cases"], inputs(stage, seed), strict=True):
            truth = check.expected(fn, batches)
            require(c["name"] == name and len(truth) == c["frames"]
                    and sum(map(len, truth)) == c["outputs"]
                    and fingerprint(batches, truth) == c["answer_sha256"], "replay inputs")
            for key in names:
                observed = check.inspect(key, runners[key], fn, batches, k, truth)
                # F estimates its own cost on the clock. Its replay must
                # obey all work bounds but can make different decisions.
                if key == "F":
                    require(well_formed_adaptive(c, observed), "adaptive replay range")
                else:
                    require(c["work"][key] == observed, "replay counts for " + key)


def well_formed_adaptive(case, observed):
    work = case["work"]
    return (work["scratch"][0] <= observed[0] <= work["lru"][0]
            and observed[1] == work["direct"][1])


def measure(stage, k, seed):
    require(os.environ.get("PYTHONHASHSEED") == HASH_SEED and not sys.flags.ignore_environment,
            "set PYTHONHASHSEED=280173")
    pins, names = sources(), roster()
    all_runners = check.methods()
    runners = {key: all_runners[key] for key in names}
    cases, rng = [], Random(seed)
    for case in inputs(stage, seed):
        print(case[0], file=sys.stderr, flush=True)
        cases.append(one(case, runners, rng, k))
    data = dict(stage=f"{stage}-{k}", seed=seed, methods=names, hash_seed=HASH_SEED,
                python=platform.python_version(), machine=platform.machine(), os=platform.system(),
                implementation=platform.python_implementation(), sources=pins, cases=cases)
    data["sha256"] = signature(data)
    verify(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--screen", action="store_true")
    mode.add_argument("--stage", choices=STAGES)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--capacity", type=int, default=16, choices=CAPS)
    parser.add_argument("--repeat", action="store_true")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if args.verify:
        verify(read(args.verify.resolve()), args.replay)
        print("Recording verified.")
    else:
        require(not args.replay, "--replay requires --verify")
        data = screen() if args.screen else measure(args.stage, args.capacity, SEEDS[int(args.repeat)])
        print(json.dumps(data, separators=(",", ":"), allow_nan=False))
