"""Measure, verify or replay six ordered lookup strategies. Python 3.10+."""

import argparse
import gc
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import time


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import methods as m
import workloads as w


FORMAT = "prefix-promotion-1"
CLOCK = "perf_counter_ns"
REPEATS = 12
SOURCES = ("methods.py", "workloads.py", "trial.py", "PLAN.md")


def _bytes(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _unique(pairs):
    data = dict(pairs)
    _require(len(data) == len(pairs), "Duplicate JSON key")
    return data


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_unique)


def sources():
    digests = {f: hashlib.sha256((HERE / f).read_bytes()).hexdigest() for f in SOURCES}
    digests["../ideas/CE/experiment.py"] = m.CE_SHA256
    return digests


def host():
    return dict(python=list(sys.version_info[:3]), implementation=sys.implementation.name,
                platform=sys.platform, machine=os.uname().machine if hasattr(os, "uname") else "other",
                gil=getattr(sys, "_is_gil_enabled", lambda: True)(), gc=gc.isenabled(),
                hash_randomization=bool(sys.flags.hash_randomization))


def orders(case_index):
    """One warm pass followed by two relabeled six-row Williams squares."""
    rng = random.Random(339749 + case_index)
    names = list(m.METHODS)
    rng.shuffle(names)
    result = [names.copy()]
    for _ in range(2):
        rng.shuffle(names)
        block = [[names[(start + i) % 6] for i in (0, 1, 5, 2, 4, 3)]
                 for start in range(6)]
        rng.shuffle(block)
        result.extend(block)
    return result


def describe(index, case, ce=None):
    domain, regime, seed, budget = case
    samples = w.generate(*case)
    key = w.KEYS[domain]
    answers = m.oracle(key, samples)
    record = dict(domain=domain, regime=regime, seed=seed, budget=budget,
                  n=len(samples[0][0]), k=samples[0][2], tables=len(samples),
                  per_table=len(samples[0][1]),
                  input_sha256=hashlib.sha256(_bytes(samples)).hexdigest(),
                  answers=[list(v) for v in answers],
                  work=m.work(key, samples, answers, ce), order=orders(index))
    return samples, answers, record


def timed(ce, domain, samples, answers, schedule, tick):
    key = w.KEYS[domain]
    values = []
    for order in schedule:
        row = []
        for method in order:
            inputs = w.clone(domain, samples)
            start = tick()
            output = m.run(method, ce, key, inputs)
            elapsed = tick() - start
            m.require(output, answers)
            _require(elapsed > 0, "Clock resolution insufficient")
            row.append(elapsed)
            del output, inputs
        values.append(row)
    return values


def collect(ce, *, measure=False):
    """Read the clock only on explicit measurement. Self-tests get dummy cells."""
    record = dict(format=FORMAT, sources=sources(), host=host(),
                  clock=CLOCK if measure else "synthetic", trials=[])
    for index, case in enumerate(w.cases()):
        # Leave the instrumented engine runs until every clock interval is over.
        samples, answers, result = describe(index, case)
        if not measure:
            result["ns"] = [[1000 + index + 11 * j + i for i in range(6)]
                            for j in range(REPEATS + 1)]
        else:
            result["ns"] = timed(ce, case[0], samples, answers, result["order"],
                                 time.perf_counter_ns)
        record["trials"].append(result)
    return record


def verify(record, ce=None, *, synthetic=False):
    expected_clock = "synthetic" if synthetic else CLOCK
    _require(type(record) is dict and set(record) ==
             {"format", "sources", "host", "clock", "trials"}, "Bad record")
    _require(record["format"] == FORMAT and record["clock"] == expected_clock,
             "Wrong study or clock")
    _require(record["sources"] == sources(), "Frozen source mismatch")
    info = record["host"]
    _require(type(info) is dict and set(info) == set(host()), "Incomplete metadata")
    version = info["python"]
    _require(type(version) is list and len(version) == 3 and
             all(type(i) is int and i >= 0 for i in version) and
             version[0] == 3 and version[1] >= 10, "Bad Python version")
    _require(all(type(info[x]) is str and info[x] for x in ("implementation", "machine", "platform"))
             and all(type(info[x]) is bool for x in ("gil", "gc", "hash_randomization")),
             "Bad host metadata")
    trials = record["trials"]
    cases = w.cases()
    _require(type(trials) is list and len(trials) == len(cases), "Wrong case count")
    for i, (case, trial) in enumerate(zip(cases, trials)):
        samples, expected, schema = describe(i, case, ce)
        _require(type(trial) is dict and set(trial) == set(schema) | {"ns"}, "Wrong fields")
        _require(_bytes({k: trial[k] for k in schema}) == _bytes(schema),
                 f"Case {i} inputs, outputs, costs or order differ")
        times = trial["ns"]
        _require(type(times) is list and len(times) == REPEATS + 1 and
                 all(type(round_) is list and len(round_) == len(m.METHODS) and
                     all(type(t) is int and 0 < t < 2**63 for t in round_) for round_ in times),
                 "Invalid clock fields")
        if ce is not None:
            domain = case[0]
            for method in m.METHODS:
                fresh = w.clone(domain, samples)
                _require(fresh == samples, "Clone differs")
                m.require(m.run(method, ce, w.KEYS[domain], fresh), expected)
    return record


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--measure", action="store_true")
    group.add_argument("--verify", type=Path, metavar="FILE")
    group.add_argument("--replay", type=Path, metavar="FILE")
    p.add_argument("--subject", type=Path, default=m.DEFAULT, help="path to the pinned CE source")
    p.add_argument("--out", type=Path, metavar="NEW")
    args = p.parse_args()
    if args.measure != (args.out is not None):
        p.error("--measure and --out NEW must be used together")
    if args.verify:
        verify(read(args.verify))
        print("Verified recording")
        return
    ce = m.load_subject(args.subject)
    if args.check:
        import check
        check.run(sys.modules[__name__], ce)
        print("All checks passed using synthetic clock values")
    elif args.replay:
        verify(read(args.replay), ce)
        print("Verified recording and replayed all methods without clocks")
    else:
        if args.out.exists():
            p.error("Output already exists")
        recording = collect(ce, measure=True)
        verify(recording, ce)
        with args.out.open("x", encoding="utf-8") as f:
            f.write(_bytes(recording).decode("utf-8") + "\n")
        print("Wrote and verified", len(recording["trials"]), "paired conditions")


if __name__ == "__main__":
    main()
