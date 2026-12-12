"""Cold starts and complete streams under the fixed edit-tracking contract."""
from __future__ import annotations

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

from check import audit, expected, inspect_run, require, same
from controls import CONTROLS

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent))
from balance import blocked_orders, check_balance

SEEDS = (399989, 771217)
HASH_SEED = "280173"
SECTIONS = {"streams": "FGHJOP", "source": "N"}
ENTRIES = ("A", "B", "E", "trie")


def read(name):
    return json.loads((BASE / name).read_bytes())


def digest(path):
    return sha256((BASE / path).read_bytes()).hexdigest()


def load(name):
    label = "changes_" + name.replace("/", "_").replace(".", "_")
    spec = spec_from_file_location(label, BASE / name)
    mod = module_from_spec(spec)
    sys.modules[label] = mod
    spec.loader.exec_module(mod)
    return mod


def methods():
    return {**CONTROLS, **{k: load(k + "/candidate.py").run for k in ENTRIES}}


def source_map(stage=None):
    names = ["../balance.py", "PLAN.md", "inputs.json", "controls.py", "check.py",
             "D/probe.py", "measure.py"] + [k + "/candidate.py" for k in ENTRIES]
    if stage is not None:
        names.append("eligibility.json")
        names += [k + "/cases.py" for k in SECTIONS[stage]]
    actual = {k: digest(k) for k in names}
    pinned = read("sources.json")
    require(actual.items() <= pinned.items(), "source digest mismatch")
    if stage == "streams":
        for k, sha in read("inputs.json").items():
            require(actual[k + "/cases.py"] == sha, "input hash for " + k)
    return actual


def screen():
    pinned = source_map()
    extra = load("D/probe.py")
    passed, failed = {}, {}
    for k, fn in methods().items():
        try:
            first = audit(fn)
            second = extra.audit(fn)
            require(second["ok"] is True, "independent screen")
        except Exception as exc:
            if k in CONTROLS:
                raise
            failed[k] = type(exc).__name__ + ": " + str(exc)
        else:
            passed[k] = {"basic": first, "independent": second}
        print(k, failed.get(k, "pass"), file=sys.stderr)
    return dict(python=platform.python_version(), passed=passed, failed=failed, sources=pinned)


def roster():
    eligible = read("eligibility.json")
    require(eligible["sources"] == source_map(), "changed implementation after screen")
    passed, failed = eligible["passed"], eligible["failed"]
    require(set(failed) <= set(ENTRIES) and not (passed.keys() & failed.keys()), "exclusions")
    names = list(CONTROLS) + [k for k in ENTRIES if k not in failed]
    require(list(passed) == names and all(x["independent"]["ok"] is True for x in passed.values()),
            "unexpected method list")
    return names


def input_ok(initial, frames):
    def valid(d, values):
        return (type(d) is dict and
                all(type(k) is str and type(v) in values for k, v in d.items()))

    types = (str, int, bytes)
    require(valid(initial, types), "snapshot keys or values")
    require(type(frames) is list and frames, "frame list")
    for delta, ids in frames:
        require(valid(delta, types + (type(None),)), "edits")
        require(type(ids) is list and all(type(k) is str for k in ids), "requests")


def one(case, runners, rng):
    name, fn, initial, frames = case
    input_ok(initial, frames)
    truth = expected(fn, initial, frames)
    require(all(type(v) in (int, str, bytes, bool, type(None)) for row in truth for v in row),
            "unexpected answer type")
    ref_initial = initial.copy()
    ref_frames = [(d.copy(), ids.copy()) for d, ids in frames]
    work = {k: list(inspect_run(run, fn, initial, frames, truth)) for k, run in runners.items()}
    rounds = []
    for timed, order in blocked_orders(runners, rng):
        times = {}
        for k in order:
            run = runners[k]
            start = perf_counter_ns()
            out = list(run(fn, initial, iter(frames)))
            duration = perf_counter_ns() - start
            require(duration > 0, "clock resolution")
            require(initial == ref_initial and frames == ref_frames, k + " mutated inputs")
            require(len(out) == len(frames) and len(set(map(id, out))) == len(frames)
                    and all(same(x, y) for x, y in zip(out, truth)), name + " mismatch " + k)
            times[k] = duration
            del out
        if timed:
            rounds.append(dict(order=order, ns=times))
    return dict(name=name, frames=len(frames), outputs=sum(map(len, truth)),
                work=work, rounds=rounds)


def verify(data):
    stage, seed = data["stage"], data["seed"]
    require(stage in SECTIONS and seed in SEEDS and data["hash_seed"] == HASH_SEED, "metadata")
    names = roster()
    require(data["methods"] == names and data["sources"] == source_map(stage), "source roster")
    cases = data["cases"]
    require(len(cases) == len(set(c["name"] for c in cases)) == 2*len(SECTIONS[stage]),
            "case names or count")
    rng = Random(seed)
    for n, record in enumerate(cases):
        prefix = SECTIONS[stage][n // 2].lower() + "-"
        require(record["name"].startswith(prefix), "family changed")
        require(type(record["frames"]) is int and record["frames"] > 0, "frames")
        count = record["outputs"]
        require(type(count) is int and count >= 0, "outputs")
        work = record["work"]
        require(set(work) == set(names), "work by method")
        require(work["direct"][0] == count, "direct calls")
        for k, (calls, reads) in work.items():
            require(type(calls) is type(reads) is int and min(calls, reads) >= 0, "negative work")
            if k in CONTROLS:
                require(calls <= count, "unexpected control calls")
            if "trie" in names:
                require(work["trie"][0] <= calls, "less than the transcript minimum")
        orders = [r["order"] for r in record["rounds"]]
        require(orders == [seq for flag, seq in blocked_orders(names, rng) if flag], "seeded order")
        check_balance(orders, names)
        for row in record["rounds"]:
            ns = row["ns"]
            require(set(ns) == set(names) and all(type(x) is int and x > 0 for x in ns.values()),
                    "timing data")


def measure(stage, seed):
    require(os.environ.get("PYTHONHASHSEED") == HASH_SEED, "set PYTHONHASHSEED=280173")
    pinned = source_map(stage)
    candidates = methods()
    runners = {k: candidates[k] for k in roster()}
    cases, rng = [], Random(seed)
    for k in SECTIONS[stage]:
        group = list(load(k + "/cases.py").cases(seed))
        require(len(group) == 2, "two cases per family")
        for case in group:
            print(case[0], file=sys.stderr, flush=True)
            cases.append(one(case, runners, rng))
    data = dict(stage=stage, python=platform.python_version(), machine=platform.machine(),
                os=platform.system(), seed=seed, hash_seed=HASH_SEED, methods=list(runners),
                cases=cases, sources=pinned)
    verify(data)
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--eligibility", action="store_true")
    mode.add_argument("--verify", type=Path)
    mode.add_argument("--stage", choices=list(SECTIONS))
    cli.add_argument("--repeat", action="store_true")
    args = cli.parse_args()
    if args.verify:
        data = json.loads(args.verify.read_bytes())
        verify(data)
        print("Verified", data["stage"], data["python"], data["seed"])
        return
    result = screen() if args.eligibility else measure(args.stage, SEEDS[args.repeat])
    print(json.dumps(result, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
