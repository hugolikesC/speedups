"""Build optional local loops, screen them, or compare full ordered streams."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import platform
from random import Random
import shlex
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(ROOT)]
import measure as m
from measure import require, t
from speedups.batched import map_batches

SPLITS = ("apps", "source", "transfer")
NATIVE = ("flat", "chain")
BASE = {**{k: m.CONTROLS[k] for k in m.SIMPLE}, "package": map_batches}
FOLDERS = {"flat": "plain", "chain": "chain"}


def read(name):
    return json.loads((HERE / name).read_bytes(), object_pairs_hook=t.unique,
                      parse_constant=t.nonfinite)


def sources():
    paths = ["PLAN.md", "runner.py", "primary.json", "plain/flat.c", "plain/flat.py",
             "plain/build.py", "plain/check.py", "chain/chain.c", "chain/chain.py",
             "chain/build.py", "chain/check.py", "transfer/cases.py", "transfer/check.py",
             "../lifetime/audit.py", "../package/sources.json"]
    pins = {key: sha256((HERE / key).read_bytes()).hexdigest() for key in paths}
    require(read("primary.json").items() <= pins.items(), "primary method changed")
    old = m.read("package/sources.json")
    extra = m.load("native/transfer/cases.py").PINS
    for path, digest in {**old, **extra}.items():
        raw = (ROOT / path).read_bytes()
        if path in extra:
            raw = raw.replace(b"\r\n", b"\n")
        require(sha256(raw).hexdigest() == digest, "source changed " + path)
        pins["../../../" + path] = digest
    return pins


def build(out, key):
    compiler = shlex.split(sysconfig.get_config_var("LDSHARED"))
    source = HERE / FOLDERS[key] / (key + ".c")
    binary = out / ("_" + key + sysconfig.get_config_var("EXT_SUFFIX"))
    command = [*compiler, "-std=c11", "-Wall", "-Wextra", "-O3", "-fPIC"]
    for p in ("include", "platinclude"):
        command.extend(("-I", sysconfig.get_path(p)))
    if sys.platform == "darwin" and not os.environ.get("SDKROOT"):
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        command.extend(("-isysroot", sdk))
    subprocess.run([*command, str(source), "-o", str(binary)], check=True)
    return binary


@contextmanager
def compiled(failures=None):
    require(platform.python_implementation() == "CPython"
            and not sysconfig.get_config_var("Py_GIL_DISABLED"), "use ordinary CPython")
    with TemporaryDirectory() as work:
        directory = Path(work).resolve()
        saved = sys.path.copy()
        sys.path.insert(0, str(directory))
        cost, methods = {}, BASE.copy()
        try:
            selected = set(NATIVE) if failures is not None else set(roster()) - set(BASE)
            for key in NATIVE:
                if key not in selected:
                    continue
                try:
                    start = perf_counter_ns()
                    binary = build(directory, key)
                    cost[key] = perf_counter_ns() - start
                    module = importlib.import_module("_" + key)
                    require(Path(module.__file__).resolve() == binary, "extension path")
                    methods[key] = m.load(f"native/{FOLDERS[key]}/{key}.py").run
                except Exception as exc:
                    if failures is None:
                        raise
                    failures[key] = "build or import " + type(exc).__name__
                    print(key, failures[key], file=sys.stderr)
            yield directory, methods, cost
        finally:
            sys.path[:] = saved


def checks(run):
    results = {"common": m.check.audit(run, "scratch")}
    for key in "HP":
        result = m.load(key + "/probe.py").audit(run)
        require(result.get("ok") is True, "independent probe " + key)
        results[key] = result
    lifetimes = m.load("lifetime/audit.py").audit(run)
    for mode in ("small_drop", "wide_drop"):
        record = lifetimes[mode]
        require(record["same_objects"] and record["extra_list_refs"] == 0, "old output retained")
        boundary = {"distinct": record["capacity"], "outside": 0}
        for phase in ("dropped", "collected", "at_next_pull", "after_empty"):
            require(record[phase] == boundary, "boundary references at " + phase)
    results["references"] = lifetimes["wide_drop"]["dropped"]
    return results


def screen():
    pins = sources()
    passed, failed = {}, {}
    with compiled(failed) as (directory, methods, _):
        for key in NATIVE:
            if key in failed:
                continue
            try:
                extra = HERE / FOLDERS[key] / "check.py"
                env = dict(os.environ, PYTHONPATH=str(directory))
                args = ["--built", str(directory)] if key == "chain" else []
                subprocess.run([sys.executable, "-B", "-bb", "-X", "dev", str(extra), *args],
                               cwd=extra.parent, env=env, check=True, stdout=sys.stderr)
                passed[key] = checks(methods[key])
            except Exception as exc:
                failed[key] = type(exc).__name__
                print(key, "did not pass", type(exc).__name__, file=sys.stderr)
            else:
                print(key, "passed", file=sys.stderr)
    return dict(python=platform.python_version(), sources=pins, passed=passed, failed=failed)


def roster():
    pins = sources()
    require(read("sources.json") == pins, "source pins")
    good = list(NATIVE)
    for tag, version in t.VERSIONS.items():
        review = read(f"eligibility-{tag}.json")
        require(review["python"] == version and review["sources"] == pins, "stale screen")
        passed, failed = review["passed"], review["failed"]
        require(set(passed) | set(failed) == set(NATIVE) and not set(passed) & set(failed),
                "screen coverage")
        for tests in passed.values():
            require(tests["references"] == {"distinct": 16, "outside": 0}
                    and all(tests[k]["ok"] is True for k in ("common", "H", "P")), "audit")
        good = [q for q in good if q in passed]
    require("flat" in good, "primary failed, no replacement")
    return [*BASE, *good]


def cases(stage, seed):
    if stage == "transfer":
        yield from m.load("native/transfer/cases.py").cases(seed)
    else:
        yield from m.inputs(stage, seed)


@lru_cache(maxsize=1)
def transfer_signatures():
    out = {}
    for seed in m.SEEDS:
        for name, fn, batches in cases("transfer", seed):
            truth = m.check.expected(fn, batches)
            for k in m.CAPS:
                limits = list(m.check.limits(batches, k))
                out[f"{seed}-{k}-{name}"] = dict(
                    name=name, answer_sha256=m.fingerprint(batches, truth), frames=len(batches),
                    outputs=sum(map(len, truth)), distinct=len({x for row in batches for x in row}),
                    lru=sum(len(row) for _, row in limits),
                    scratch=sum(len(s) for s, _ in limits))
    require(len(out) == 8, "transfer data")
    return out


def references(stage, seed, k):
    if stage == "transfer":
        raw = transfer_signatures()
        return [item for key, item in raw.items() if key.startswith(f"{seed}-{k}-")]
    old = m.read(f"{stage}-{k}-315-{seed}.json")
    m.verify(old)
    out = []
    for c in old["cases"]:
        record = {q: c[q] for q in ("name", "frames", "outputs", "answer_sha256")}
        record.update(distinct=c["work"]["direct"][1], lru=c["work"]["lru"][0],
                      scratch=c["work"]["scratch"][0])
        out.append(record)
    return out


def verify(data):
    stage, cap = data["stage"].split("-")
    seed, k = data["seed"], int(cap)
    names = roster()
    require(stage in SPLITS and seed in m.SEEDS and k in m.CAPS and str(k) == cap, "stage")
    require(data["methods"] == names and data["sources"] == sources(), "methods")
    require(data["sha256"] == m.signature(data), "observation digest")
    require(data["implementation"] == "CPython" and data["hash_seed"] == m.HASH_SEED, "runtime")
    require(all(type(data[key]) is str and data[key] for key in
                ("python", "compiler", "machine", "os")), "runtime metadata")
    cost = data["build_ns"]
    require(set(cost) == set(names) - set(BASE)
            and all(type(v) is int and v > 0 for v in cost.values()),
            "compilation metadata")
    require(m.load("S/audit.py").verify(data) is True, "timing audit")
    rng = Random(seed)
    for c, old in zip(data["cases"], references(stage, seed, k), strict=True):
        require(all(c[q] == old[q] for q in ("name", "frames", "outputs", "answer_sha256")),
                "inputs differ")
        for key, w in c["work"].items():
            metric = ("outputs" if key == "direct" else
                      "lru" if key in ("lru", "ordered") else "scratch")
            require(w == [old[metric], old["distinct"]], "different work " + key)
        orders = [s["order"] for s in c["rounds"]]
        require(orders == [o for timed, o in m.blocked_orders(names, rng) if timed], "order")
        m.check_balance(orders, names)


def measure(stage, k, seed, methods, build_time):
    require(os.environ.get("PYTHONHASHSEED") == m.HASH_SEED and not sys.flags.ignore_environment,
            "set PYTHONHASHSEED=280173")
    admitted = {key: methods[key] for key in roster()}
    rng = Random(seed)
    rows = [m.one(case, admitted, rng, k) for case in cases(stage, seed)]
    data = dict(stage=f"{stage}-{k}", seed=seed, methods=list(admitted), hash_seed=m.HASH_SEED,
                python=platform.python_version(), implementation=platform.python_implementation(),
                machine=platform.machine(), os=platform.system(), sources=sources(), cases=rows,
                compiler=shlex.split(sysconfig.get_config_var("LDSHARED"))[0].split("/")[-1],
                build_ns=build_time)
    data["sha256"] = m.signature(data)
    verify(data)
    return data


def save(data):
    return json.dumps(data, separators=(",", ":"), allow_nan=False)


def series(folder):
    tag, = [key for key, version in t.VERSIONS.items() if version == platform.python_version()]
    folder.mkdir(parents=True, exist_ok=True)
    with compiled() as (_, methods, cost):
        for stage in SPLITS:
            for k in m.CAPS:
                for seed in m.SEEDS:
                    file = folder / f"{stage}-{k}-{tag}-{seed}.json"
                    print(file.name, flush=True)
                    data = measure(stage, k, seed, methods, cost)
                    with file.open("x", encoding="utf-8") as output:
                        output.write(save(data) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--screen", action="store_true")
    group.add_argument("--series", type=Path)
    group.add_argument("--verify", type=Path)
    group.add_argument("--stage", choices=SPLITS)
    parser.add_argument("--capacity", type=int, choices=m.CAPS, default=16)
    parser.add_argument("--repeat", action="store_true")
    parser.add_argument("--check-roster", action="store_true",
                        help="require that every measured method passes a fresh screen")
    args = parser.parse_args()
    if args.check_roster and not args.screen:
        parser.error("--check-roster requires --screen")
    if args.screen:
        results = screen()
        print(save(results))
        require("flat" in results["passed"], "primary method failed")
        if args.check_roster:
            require(set(roster()) - set(BASE) <= set(results["passed"]), "check failed")
    elif args.verify:
        verify(read(args.verify.resolve()))
        print("Recording verified.")
    elif args.series:
        series(args.series)
    else:
        with compiled() as (_, methods, cost):
            print(save(measure(args.stage, args.capacity, m.SEEDS[int(args.repeat)], methods, cost)))
