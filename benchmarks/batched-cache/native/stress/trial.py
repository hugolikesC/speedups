"""Matched list drivers and controlled eviction tests for three native cache loops."""
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "confirmation"))
import drive as d
from drive import m, n, require, t

GRID = (16, 64, 256, 1024)
METHODS = ("direct", "lru", "c_direct", "c_lru", "flat", "chain", "trim")
EXTRA = (("tax", "invoke"), ("trim", "trim"))
STAGES = [(f"grid-{k}", (469511,)) for k in GRID] + [
    (f"apps-{k}", m.SEEDS) for k in m.CAPS]


def read(path):
    return n.read(HERE / path)


def pins():
    require(set(n.NATIVE) <= set(n.roster()), "native roster")
    paths = ["PLAN.md", "trial.py", "../sources.json", "../confirmation/drive.py",
             "../confirmation/Q/grid.py", "../confirmation/Q/check.py"]
    for folder, key in EXTRA:
        paths.extend(f"../{folder}/{name}" for name in (key + ".c", key + ".py",
                                                        "check.py", "build.py"))
    return {key: sha256((HERE / key).read_bytes()).hexdigest() for key in paths}


@contextmanager
def build():
    with n.compiled() as (directory, methods, costs):
        extensions = {}
        for folder, key in EXTRA:
            builder = m.load(f"native/{folder}/build.py")
            start = perf_counter_ns()
            binary = builder.build(directory)
            costs[key] = perf_counter_ns() - start
            extension = importlib.import_module("_" + key)
            require(Path(extension.__file__).resolve() == binary, "unexpected extension path")
            extensions[key] = m.load(f"native/{folder}/{key}.py")
        runners = dict(direct=methods["direct"], lru=methods["lru"],
                       c_direct=extensions["invoke"].direct, c_lru=extensions["invoke"].run,
                       flat=methods["flat"], chain=methods["chain"], trim=extensions["trim"].run)
        require(list(runners) == list(METHODS), "runner order")
        yield runners, costs


def cases(stage, seed):
    task, size = stage.split("-")
    if task == "apps":
        yield from m.inputs("apps", seed)
    else:
        require(task == "grid", "no such stage")
        yield from d.module("Q/grid").cases(int(size))


def reference(case, k):
    name, fn, batches = case
    truth = m.check.expected(fn, batches)
    peak, traces = d.expected_calls(batches, k)
    subset = {"c_direct": "direct", "c_lru": "lru", "flat": "chain", "trim": "chain"}
    trace = {key: traces[subset.get(key, key)] for key in METHODS}
    counts = d.work(traces)
    record = dict(name=name, frames=len(batches), outputs=sum(map(len, batches)), peak=peak,
                  work={key: counts[subset.get(key, key)] for key in METHODS},
                  answer_sha256=m.fingerprint(batches, truth))
    return record, trace, truth


def catalog():
    streams = {}
    for stage, seeds in STAGES:
        k = int(stage.split("-")[1])
        for seed in seeds:
            records = [reference(case, k)[0] for case in cases(stage, seed)]
            count = 10 if stage.startswith("grid") else 12
            require(len(records) == len({c["name"] for c in records}) == count, "case count")
            if count == 12:
                familiar = m.read(f"{stage}-315-{seed}.json")
                m.verify(familiar)
                for c, old in zip(records, familiar["cases"], strict=True):
                    require(all(c[q] == old[q] for q in
                                ("name", "outputs", "frames", "answer_sha256")), "different input")
                    for method in ("direct", "lru", "chain"):
                        original = "scratch" if method == "chain" else method
                        require(c["work"][method] == old["work"][original], "different work")
            streams[f"{stage}-{seed}"] = records
    return dict(sources=pins(), streams=streams)


def fixed(stage, seed):
    locked = read("catalog.json")
    require(locked["sources"] == pins(), "source mismatch")
    require(seed in dict(STAGES).get(stage, ()), "unknown stage or seed")
    return locked["streams"][f"{stage}-{seed}"]


def verify(data):
    stage, seed = data["stage"], data["seed"]
    records = fixed(stage, seed)
    require(data["methods"] == list(METHODS) and data["sources"] == pins(), "methods")
    require(data["sha256"] == m.signature(data), "record digest")
    require(data["implementation"] == "CPython" and data["hash_seed"] == m.HASH_SEED, "runtime")
    builds = data["build_ns"]
    require(set(builds) == {"flat", "chain", "invoke", "trim"}
            and all(type(v) is int and v > 0 for v in builds.values()), "compilation costs")
    rng = Random(seed)
    for c, ref in zip(data["cases"], records, strict=True):
        require({k: v for k, v in c.items() if k != "rounds"} == ref, "reference")
        for row in c["rounds"]:
            require(set(row["ns"]) == set(METHODS) and
                    all(type(v) is int and v > 0 for v in row["ns"].values()), "duration")
        orders = [row["order"] for row in c["rounds"]]
        require(orders == [order for timed, order in m.blocked_orders(METHODS, rng) if timed],
                "round order")
        m.check_balance(orders, METHODS)


def run(stage, seed, methods, costs, timed):
    k = int(stage.split("-")[1])
    rng, rows = Random(seed), []
    for case, ref in zip(cases(stage, seed), fixed(stage, seed), strict=True):
        _, fn, batches = case
        saved = deepcopy(batches)
        record, traces, truth = reference(case, k)
        require(record == ref, "input, work or answer mismatch")
        for key, method in methods.items():
            d.validate(method, k, fn, batches, truth, traces[key])
            require(saved == batches, "input mutation")
        if timed:
            choices = {key: (method, k) for key, method in methods.items()}
            record["rounds"] = d.clocks(choices, fn, batches, saved, truth, rng)
        rows.append(record)
    if not timed:
        return len(rows) * len(methods)
    data = dict(stage=stage, seed=seed, methods=list(methods), hash_seed=m.HASH_SEED,
                python=platform.python_version(), implementation=platform.python_implementation(),
                machine=platform.machine(), os=platform.system(), sources=pins(), cases=rows,
                build_ns=costs)
    data["sha256"] = m.signature(data)
    verify(data)
    return data


def replay():
    count = 0
    with build() as (methods, costs):
        n.checks(methods["trim"])
        for stage, seeds in STAGES:
            for seed in seeds:
                count += run(stage, seed, methods, costs, False)
    print(f"Verified {count} method and stream combinations, including exact call order.")


def measure(folder):
    require(os.environ.get("PYTHONHASHSEED") == m.HASH_SEED and not sys.flags.ignore_environment,
            "use PYTHONHASHSEED=280173")
    tag, = [key for key, version in t.VERSIONS.items() if version == platform.python_version()]
    folder.mkdir(parents=True, exist_ok=True)
    with build() as (methods, costs):
        for stage, seeds in STAGES:
            for seed in seeds:
                dest = folder / f"{stage}-{tag}-{seed}.json"
                print(dest.name, flush=True)
                data = run(stage, seed, methods, costs, True)
                with dest.open("x", encoding="utf-8") as f:
                    f.write(n.save(data) + "\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--catalog", action="store_true")
    group.add_argument("--check", action="store_true")
    group.add_argument("--replay", action="store_true")
    group.add_argument("--measure", type=Path)
    group.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.catalog:
        print(json.dumps(catalog(), indent=2, sort_keys=True))
    elif args.check:
        require(catalog() == read("catalog.json"), "different catalog")
        print("Checked the grid and all familiar inputs.")
    elif args.replay:
        replay()
    elif args.measure:
        measure(args.measure)
    else:
        verify(read(args.verify.resolve()))
        print("Checked recording.")
