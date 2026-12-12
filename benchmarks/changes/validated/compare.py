"""Measure the packaged validator on both public suites under the same clock."""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import platform
from random import Random
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parents[1]
sys.path[:0] = [str(BASE), str(ROOT)]
import measure as protocol
import tables
from measure import require
from speedups import TrackedMap, validated

require(Path(validated.__file__).resolve() == ROOT / "speedups/validated.py", "wrong module")
retest = protocol.load("retest/benchmark.py")
SUITES = {
    "initial": ("", "streams", protocol.SEEDS),
    "retest": ("retest/", "streams", retest.SEEDS),
    "imports": ("", "source", protocol.SEEDS),
    "editions": ("retest/", "source", retest.SEEDS),
}
CONTROLS = ("direct", "validate", "V", "tracked")


def tracked(fn, initial, frames):
    return TrackedMap(fn, initial).stream(frames)


METHODS = dict(direct=protocol.CONTROLS["direct"], validate=protocol.CONTROLS["validate"],
               V=protocol.load("retest/V/candidate.py").run, tracked=tracked,
               package=validated.map_edits)


def sources(split):
    prefix, stage, _ = SUITES[split]
    groups = (retest.FAMILIES if prefix else protocol.SECTIONS)[stage]
    files = ["../../speedups/" + name + ".py" for name in ("__init__", "tracked", "validated")]
    files += ["../balance.py", "measure.py", "check.py", "controls.py", "tables.py",
              "retest/benchmark.py", "retest/V/candidate.py", "validated/compare.py"]
    files += [prefix + group + "/cases.py" for group in groups]
    return {name: protocol.digest(name) for name in files}


def screen():
    for check in (protocol.audit, retest.check_dashboard.audit,
                  protocol.load("D/probe.py").audit, protocol.load("retest/Q/probe.py").audit,
                  protocol.load("retest/audit/audit.py").audit):
        stats = check(validated.map_edits)
        require(type(stats) is dict and stats.get("ok", True) is True, "contract probe")
    print("Package passed five edit-stream audits.")


def reference(split, seed):
    # The old direct and validating controls are deterministic. Their work
    # counts let us check the inputs without rerunning historical Git queries.
    prefix, stage, _ = SUITES[split]
    return protocol.read(f"{prefix}{stage}-315-{seed}.json")["cases"]


def verify(data):
    split, seed = data["stage"], data["seed"]
    require(split in SUITES and seed in SUITES[split][2], "suite metadata")
    require(data["hash_seed"] == protocol.HASH_SEED and data["methods"] == list(METHODS),
            "wrong hash seed or roster")
    require(data["sha256"] == retest.checksum(data), "observations changed")
    require(data["sources"] == sources(split), "implementation or workload changed")
    require(data["implementation"] == "CPython", "interpreter")
    rng = Random(seed)
    for c, ref in zip(data["cases"], reference(split, seed), strict=True):
        require(all(c[k] == ref[k] for k in ("name", "frames", "outputs")), "case signature")
        w = c["work"]
        require(set(w) == set(METHODS), "work roster")
        for key, (calls, reads) in w.items():
            require(type(calls) is type(reads) is int and 0 <= calls <= c["outputs"]
                    and reads >= 0, "work range")
            if key != "tracked":
                match = "direct" if key == "direct" else "validate"
                require(w[key] == ref["work"][match], "unexpected calls or reads")
        orders = [row["order"] for row in c["rounds"]]
        require(orders == [o for timed, o in protocol.blocked_orders(METHODS, rng) if timed],
                "shuffled order")
        protocol.check_balance(orders, METHODS)
        for row in c["rounds"]:
            ns = row["ns"]
            require(set(ns) == set(METHODS)
                    and all(type(v) is int and v > 0 for v in ns.values()), "trial times")


def measure(split, repeat):
    require(os.environ.get("PYTHONHASHSEED") == protocol.HASH_SEED
            and not sys.flags.ignore_environment, "set PYTHONHASHSEED=280173")
    prefix, stage, seeds = SUITES[split]
    seed = seeds[int(repeat)]
    families = (retest.FAMILIES if prefix else protocol.SECTIONS)[stage]
    inputs = protocol.read(prefix + "sources.json")
    pins = sources(split)
    cases, rng = [], Random(seed)
    for family in families:
        path = prefix + family + "/cases.py"
        require(pins[path] == inputs[family + "/cases.py"], "workload changed")
        for case in protocol.load(path).cases(seed):
            cases.append(protocol.one(case, METHODS, rng))
    data = dict(stage=split, seed=seed, python=platform.python_version(),
                implementation=platform.python_implementation(), machine=platform.machine(),
                os=platform.system(), hash_seed=protocol.HASH_SEED, methods=list(METHODS),
                sources=pins, cases=cases)
    data["sha256"] = retest.checksum(data)
    verify(data)
    return data


def corrupt(data):
    for path, value, rehash in (
        (("rounds", 0, "ns", "package"), True, True),
        (("rounds", 0, "ns", "direct"), 17, False),
        (("rounds", 1, "order"), [], True),
        (("work", "package", 0), -1, True),
        (("work", "validate", 1), 123456789, True),
        (("name",), "another case", True),
    ):
        copy = deepcopy(data)
        row = copy["cases"][0]
        for key in path[:-1]:
            row = row[key]
        row[path[-1]] = value
        if rehash:
            copy["sha256"] = retest.checksum(copy)
        try:
            verify(copy)
        except ValueError:
            continue
        raise AssertionError(f"accepted corruption of {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--stage", choices=SUITES)
    group.add_argument("--check", action="store_true")
    group.add_argument("--verify", type=Path)
    parser.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    if args.check:
        screen()
    elif args.verify:
        run = json.loads(args.verify.read_bytes(), object_pairs_hook=tables.unique,
                         parse_constant=tables.nonfinite)
        verify(run)
        corrupt(run)
        print("Verified the recording and rejected six mutations.")
    else:
        print(json.dumps(measure(args.stage, args.repeat), allow_nan=False, separators=(",", ":")))
