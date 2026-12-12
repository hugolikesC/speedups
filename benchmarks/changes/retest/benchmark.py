"""Secondary comparisons after rejection of the registered update method."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import check_dashboard
import measure as protocol
from measure import require
import tables

SEEDS = (451719, 894631)
FAMILIES = {"streams": "CDKLMR", "source": "N"}
NEW = ("V", "W", "X", "Y", "Z")
REGISTERED = "E"
FIXED = ("direct", "flush", "validate", "indexed", "V", "W", "X")
SCREENS = ("eligibility.json", "eligibility-310.json", "eligibility-313.json")


def read(path):
    return json.loads((HERE / path).read_bytes(), object_pairs_hook=tables.unique,
                      parse_constant=tables.nonfinite)


def digest(path):
    return sha256((HERE / path).read_bytes()).hexdigest()


def methods():
    return {**protocol.methods(), **{k: protocol.load(f"retest/{k}/candidate.py").run
                                    for k in NEW}}


def sources(stage=None):
    original = protocol.source_map()
    names = ["benchmark.py", "inputs.json", "workloads.json", "PLAN.md", "../sources.json", "../tables.py",
             "../check_dashboard.py", "Q/probe.py", "audit/audit.py"]
    names += ["../" + path for path in original]
    names += [f"{k}/candidate.py" for k in NEW]
    if stage is not None:
        names.extend(SCREENS)
        names += [f"{k}/cases.py" for k in FAMILIES[stage]]
    return {name: digest(name) for name in names}


def pinned(stage=None):
    observed = sources(stage)
    require(observed.items() <= read("sources.json").items(), "source changed")
    if stage:
        for k in FAMILIES[stage]:
            require(observed[f"{k}/cases.py"] == read("workloads.json")[k], "new input")
        require(read("inputs.json").items() <= read("workloads.json").items(), "input change")
    return observed


def screen():
    pins = pinned()
    tests = {"dashboard": check_dashboard.audit,
             "original": protocol.audit,
             "independent": protocol.load("D/probe.py").audit,
             "follow_up": protocol.load("retest/Q/probe.py").audit,
             "regressions": protocol.load("retest/audit/audit.py").audit}
    passed, failed = {}, {}
    for name, fn in methods().items():
        checks = {}
        for label, test in tests.items():
            try:
                stats = test(fn)
                require(type(stats) is dict and stats.get("ok", True) is True, "failed probe")
                checks[label] = stats
            except Exception as exc:
                if name in protocol.CONTROLS:
                    raise
                failed[name] = dict(check=label, reason=type(exc).__name__ + ": " + str(exc))
                break
        else:
            passed[name] = checks
        print(name, failed.get(name, "pass"), file=sys.stderr, flush=True)
    require(REGISTERED in failed, "published dashboard counterexample did not reproduce")
    return dict(python=platform.python_version(), passed=passed, failed=failed, sources=pins)


def roster():
    candidates = list(protocol.CONTROLS) + list(protocol.ENTRIES) + list(NEW)
    names = candidates.copy()
    for path, tag in zip(SCREENS, tables.VERSIONS):
        record = read(path)
        require(record["python"] == tables.VERSIONS[tag] and record["sources"] == pinned(),
                "wrong screening version or source")
        failed, passed = record["failed"], record["passed"]
        require(REGISTERED in failed and not (failed.keys() & protocol.CONTROLS.keys())
                and set(failed) <= set(candidates), "exclusions")
        require([m for m in candidates if m not in failed] == list(passed), "screen roster")
        for value in passed.values():
            require(set(value) == {"dashboard", "original", "independent", "follow_up", "regressions"} and
                    all(v.get("ok", True) is True for v in value.values()), "incomplete screen")
        names = [m for m in names if m in passed]
    require(REGISTERED not in names, "no primary replacement permitted")
    return names


def cases(stage, seed):
    for k in FAMILIES[stage]:
        group = list(protocol.load(f"retest/{k}/cases.py").cases(seed))
        require(len(group) == 2, "two new workloads per family")
        for case in group:
            require(case[0].startswith(k.lower() + "-"), "wrong workload family")
            yield case


def checksum(record):
    raw = {k: v for k, v in record.items() if k != "sha256"}
    return sha256(json.dumps(raw, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def verify(record):
    stage, seed = record["stage"], record["seed"]
    require(stage in FAMILIES and seed in SEEDS and record["hash_seed"] == protocol.HASH_SEED,
            "protocol metadata")
    require(record["sha256"] == checksum(record), "observation hash")
    names = roster()
    require(record["sources"] == pinned(stage) and record["methods"] == names,
            "changed source or roster")
    rows = record["cases"]
    require(len(rows) == 2*len(FAMILIES[stage]) == len({r["name"] for r in rows}), "case list")
    rng = Random(seed)
    for i, row in enumerate(rows):
        require(row["name"].startswith(FAMILIES[stage][i//2].lower() + "-"), "case order")
        require(type(row["frames"]) is int and row["frames"] > 0 and
                type(row["outputs"]) is int and row["outputs"] >= 0, "sizes")
        w = row["work"]
        require(set(w) == set(names) and w["direct"][0] == row["outputs"], "work roster")
        for k, (calls, reads) in w.items():
            require(type(calls) is type(reads) is int and min(calls, reads) >= 0, "work count")
            if k in protocol.CONTROLS:
                require(calls <= row["outputs"], "too many calls")
            if "trie" in names:
                require(calls >= w["trie"][0], "below history lower bound")
        orders = [r["order"] for r in row["rounds"]]
        require(orders == [o for timed, o in protocol.blocked_orders(names, rng) if timed],
                "unregistered timing order")
        protocol.check_balance(orders, names)
        for trial in row["rounds"]:
            require(set(trial["ns"]) == set(names) and
                    all(type(t) is int and t > 0 for t in trial["ns"].values()), "durations")


def measure(stage, seed):
    require(os.environ.get("PYTHONHASHSEED") == protocol.HASH_SEED
            and not sys.flags.ignore_environment, "set PYTHONHASHSEED=280173")
    pins, methods_by_name = pinned(stage), methods()
    runners = {k: methods_by_name[k] for k in roster()}
    rows, rng = [], Random(seed)
    for case in cases(stage, seed):
        print(case[0], file=sys.stderr, flush=True)
        rows.append(protocol.one(case, runners, rng))
    data = dict(stage=stage, python=platform.python_version(), machine=platform.machine(),
                os=platform.system(), seed=seed, hash_seed=protocol.HASH_SEED,
                methods=list(runners), sources=pins, cases=rows)
    data["sha256"] = checksum(data)
    verify(data)
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--eligibility", action="store_true")
    mode.add_argument("--verify", type=Path)
    mode.add_argument("--stage", choices=list(FAMILIES))
    cli.add_argument("--repeat", action="store_true")
    args = cli.parse_args()
    if args.verify:
        data = read(args.verify.resolve())
        verify(data)
        print("Verified", data["stage"], data["python"], data["seed"])
        return
    result = screen() if args.eligibility else measure(args.stage, SEEDS[args.repeat])
    print(json.dumps(result, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
