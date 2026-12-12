"""Time the package and release fix separately from the original comparison."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(ROOT)]
import measure as m
from measure import check, require, t
from speedups import batched

release = m.load("lifetime/release.py")
lifetime = m.load("lifetime/audit.py")
require(Path(batched.__file__).resolve() == ROOT / "speedups/batched.py", "package path")
METHODS = {**m.CONTROLS, "release": release.run, "package": batched.map_batches}


def sources():
    names = ["speedups/__init__.py", "speedups/batched.py"]
    names += ["benchmarks/batched-cache/" + f for f in
              ("package/compare.py", "lifetime/release.py", "lifetime/audit.py",
               "controls.py", "check.py", "measure.py", "A/bounds.py", "S/audit.py",
               "inputs.json", "source.json", "H/probe.py", "P/probe.py")]
    names += ["benchmarks/balance.py", "benchmarks/changes/tables.py"]
    names += ["benchmarks/batched-cache/" + k + "/cases.py"
              for group in m.STAGES.values() for k in group]
    pins = {f: sha256((ROOT / f).read_bytes()).hexdigest() for f in names}
    for key, digest in {**m.read("inputs.json"), **m.read("source.json")}.items():
        require(pins["benchmarks/batched-cache/" + key + "/cases.py"] == digest, "inputs")
    return pins


def screen():
    for name in ("release", "package"):
        fn = METHODS[name]
        check.audit(fn, "scratch")
        for letter in "HP":
            require(m.load(letter + "/probe.py").audit(fn)["ok"] is True, "independent audit")
        try:
            result = lifetime.audit(fn)
        except RuntimeError as exc:
            if "GIL-enabled" not in str(exc):
                raise
            print("Skipped CPython-specific lifetime probe.")
        else:
            for label in ("small_drop", "wide_drop"):
                record = result[label]
                require(record["same_objects"] and record["extra_list_refs"] == 0, "yielded list")
                for phase in ("dropped", "collected", "at_next_pull", "after_empty"):
                    require(record[phase] == dict(distinct=record["capacity"], outside=0),
                            f"extra references at {phase}")
        print(name, "passed")


def verify(data):
    stage, size = data["stage"].split("-")
    k, seed = int(size), data["seed"]
    require(stage in m.STAGES and k in m.CAPS and size == str(k) and seed in m.SEEDS, "stage")
    require(data["methods"] == list(METHODS) and data["hash_seed"] == m.HASH_SEED, "protocol")
    require(data["implementation"] == "CPython", "interpreter")
    require(data["sha256"] == m.signature(data), "record digest")
    require(data["sources"] == sources() == m.read("package/sources.json"), "changed code")
    require(m.load("S/audit.py").verify(data) is True, "clock audit")
    ref = m.read(f"{stage}-{k}-315-{seed}.json")
    m.verify(ref)
    rng = Random(seed)
    for row, earlier in zip(data["cases"], ref["cases"], strict=True):
        require(all(row[key] == earlier[key] for key in ("name", "answer_sha256", "frames", "outputs")),
                "changed workloads")
        for name, pair in row["work"].items():
            control = name if name in m.CONTROLS else "scratch"
            require(pair == earlier["work"][control], "work counts")
        orders = [r["order"] for r in row["rounds"]]
        require(orders == [s for timed, s in m.blocked_orders(METHODS, rng) if timed], "order")
        m.check_balance(orders, METHODS)


def measure(stage, k, seed):
    require(os.environ.get("PYTHONHASHSEED") == m.HASH_SEED
            and not sys.flags.ignore_environment, "set PYTHONHASHSEED=280173")
    pins, rng = sources(), Random(seed)
    require(pins == m.read("package/sources.json"), "source pin")
    rows = [m.one(case, METHODS, rng, k) for case in m.inputs(stage, seed)]
    data = dict(stage=f"{stage}-{k}", seed=seed, methods=list(METHODS), hash_seed=m.HASH_SEED,
                python=platform.python_version(), machine=platform.machine(), os=platform.system(),
                implementation=platform.python_implementation(), sources=pins, cases=rows)
    data["sha256"] = m.signature(data)
    verify(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--stage", choices=m.STAGES)
    group.add_argument("--check", action="store_true")
    group.add_argument("--verify", type=Path)
    parser.add_argument("--capacity", type=int, choices=m.CAPS, default=16)
    parser.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    if args.check:
        screen()
    elif args.verify:
        verify(m.read(args.verify.resolve()))
        print("Recording verified.")
    else:
        data = measure(args.stage, args.capacity, m.SEEDS[int(args.repeat)])
        print(json.dumps(data, separators=(",", ":"), allow_nan=False))
