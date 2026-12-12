"""Compare fully checked native query evaluators on the three published workloads."""
from __future__ import annotations

import argparse
import gc
from importlib import util
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "transfer"))
import measure as earlier
from measure import t, study

GROUPS = earlier.GROUPS
NATIVE = {"NativeDirect": "direct", "Masked": "masked"}
BASE = ("Simple", "Retained")
EXTRA = {"previous": ("Slots", "F"), "project": ("Fresh", "Edited"), "new": ("Slots", "Special")}


def methods(group):
    return (*BASE, "Trusted", "Checked", *NATIVE, *EXTRA[group])


def orders(group, key):
    rename = dict(zip(earlier.facts(group)[3], methods(group), strict=True))
    return [[rename[n] for n in order] for order in earlier.orders(group, key)]


def pins():
    paths = ["trial.py", "PLAN.md", "audit/check.py"]
    paths += [d + "/" + n for d in NATIVE.values() for n in ("queries.c", "build.py", "check.py")]
    return dict(files={p: t.digest((HERE / p).read_bytes()) for p in paths},
                inputs={g: t.fingerprint(earlier.evidence(g)) for g in GROUPS})


def load(binary, name):
    spec = util.spec_from_file_location(name + "._fastqueries", binary)
    ext = util.module_from_spec(spec)
    spec.loader.exec_module(ext)
    return ext.make


def factories(root):
    makers, builds, types = {}, {}, set()
    for name, base in NATIVE.items():
        build = t.module(HERE, base + "/build.py").build
        start = perf_counter_ns()
        binary = build(root / base)
        compiled = perf_counter_ns()
        make = load(binary, name)
        loaded = perf_counter_ns()
        engine = make((2,), 1, lambda q, read, ask: read(0))
        t.need(engine.apply({0: 5}, (0,)) == (5,) and type(engine) not in types, "binary identity")
        types.add(type(engine))
        makers[name] = make
        builds[name] = dict(binary_sha256=t.digest(binary.read_bytes()),
                            build_ns=compiled-start, load_ns=loaded-compiled)
    return makers, builds


def audit(root):
    py = [sys.executable, "-I", "-B", "-S", "-X", "dev", "-bb"]
    for base in NATIVE.values():
        binary = t.module(HERE, base + "/build.py").build(root / base)
        subprocess.run([*py, HERE / "audit/check.py", "--module", binary], check=True)
        args = (["--module", binary, "--public", HERE.parent] if base == "masked"
                else ["--requests", HERE.parent])
        subprocess.run([*py, HERE / base / "check.py", *args], check=True)


def attach(makers, sample, answers, info):
    for name in NATIVE:
        info["calls"][name] = study.count_calls(makers[name], sample, answers)
    t.need(study.signature(sample) == info["input_sha256"], "input mutation")


def measure(root):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173")
    native, builds = factories(root)
    record = dict(builds=builds, sources=pins(), hash_seed=t.HASH_SEED,
                  python=platform.python_version(), implementation=platform.python_implementation(),
                  system=platform.system(), machine=platform.machine(), groups={})
    for group in GROUPS:
        items = record["groups"][group] = {}
        for key, sample, info, answers, general in earlier.samples(group):
            print(group, key, file=sys.stderr, flush=True)
            makers = {**general, **native}
            attach(native, sample, answers, info)
            gc.collect()
            passes = []
            for order in orders(group, key):
                ns = {}
                for name in order:
                    gc.collect(0)
                    ns[name], outputs = study.timed(makers[name], sample)
                    study.compare(outputs, answers, (key, name))
                    t.need(study.signature(sample) == info["input_sha256"], "input mutation")
                    del outputs
                passes.append(dict(order=order, ns=ns, checked=info["output_sha256"]))
            items[key] = dict(info=info, rounds=passes)
    record["sha256"] = t.fingerprint(record)
    return verify(record, native)


def verify(record, native=None):
    t.need(t.fingerprint({k: v for k, v in record.items() if k != "sha256"}) == record["sha256"],
           "record digest")
    t.need(record["sources"] == pins() and record["hash_seed"] == t.HASH_SEED, "sources")
    t.need(record["implementation"] == "CPython" and set(record["groups"]) == set(GROUPS), "runtime")
    t.need(set(record["builds"]) == set(NATIVE), "builds")
    for entry in record["builds"].values():
        t.need(len(bytes.fromhex(entry["binary_sha256"])) == 32 and
               all(type(entry[k]) is int and entry[k] > 0 for k in ("build_ns", "load_ns")), "binary")
    for group in GROUPS:
        items = record["groups"][group]
        seen = set()
        for key, sample, info, answers, _ in earlier.samples(group):
            t.need(key not in seen, key)
            seen.add(key)
            rec = items[key]
            calls = rec["info"]["calls"]
            t.need(calls["NativeDirect"] == calls["Retained"]
                   and type(calls["Masked"]) is int and 0 <= calls["Masked"] <= calls["NativeDirect"],
                   (group, key, "calls"))
            if native is not None:
                attach(native, sample, answers, info)
            else:
                info["calls"].update({name: calls[name] for name in NATIVE})
            t.need(rec["info"] == info, (group, key, "answers, inputs or counts"))
            for row, order in zip(rec["rounds"], orders(group, key), strict=True):
                t.need(order == row["order"] and row["checked"] == info["output_sha256"]
                       and set(row["ns"]) == set(methods(group)), "order or digest")
                t.need(all(type(n) is int and n > 0 for n in row["ns"].values()), "timers")
        t.need(seen == set(items) and len(seen) == earlier.facts(group)[0], "group size")
    return record


def costs(record, group):
    result = {}
    direct = BASE if group == "project" else (*BASE, "Slots")
    for key, case in record["groups"][group].items():
        row = {m: median(r["ns"][m] for r in case["rounds"][1:]) for m in methods(group)}
        row["PythonDirect"] = min(row[m] for m in direct)
        if group == "project":
            row["Special"] = min(row["Fresh"], row["Edited"])
        result[key] = row
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--audit", action="store_true")
    action.add_argument("--measure", type=Path)
    action.add_argument("--verify", type=Path, nargs="+")
    action.add_argument("--replay", type=Path, nargs="+")
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        root = Path(folder)
        if args.audit:
            audit(root)
        elif args.measure:
            if args.measure.exists():
                parser.error("choose a new file")
            t.save(args.measure, measure(root))
        else:
            engines = factories(root)[0] if args.replay else None
            for path in args.replay or args.verify:
                verify(t.read(path), engines)
                print("Replayed" if engines else "Verified", path.name)


if __name__ == "__main__":
    main()
