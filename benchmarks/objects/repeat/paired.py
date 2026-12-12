"""Paired measurements of compact dictionary encoders in fresh interpreter processes."""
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
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import trial as study
from trial import t

COUNT = 16
GROUPS = ("test", "project")
CLOCKS = ("Fresh", "Warm", "Pipeline")
NAMES = ("A", "orjson")
VERSION = study.EXTERNAL["orjson"]


def pins():
    files = ("PLAN.md", "paired.py", "../choice.json", "../test.json", "../project.json",
             "../A/objects.c", "../build.py", "../trial.py", "../../sequence_trials.py")
    return {p: t.digest((HERE / p).read_bytes()) for p in files}


def prepare(root=None):
    t.need(study.selection("test")["selected"] == "A", "selection")
    items = {}
    for g in GROUPS:
        source = t.read(BASE / (g + ".json"))
        t.need(source["sha256"] == t.fingerprint({k: v for k, v in source.items() if k != "sha256"})
               and source["group"] == g and source["sources"] == study.evidence(g), "source")
        subset = items[g] = {}
        for index, (key, records, expected, info) in enumerate(study.samples(g)):
            parent = source["cases"][key]
            t.need(parent["info"] == info and not parent["excluded"], "compatibility")
            # Newlines cannot occur literally in compact strings. Keep the exact reference bytes.
            lines = b"\n".join(expected)
            packed = b"[" + b",".join(expected) + b"]"
            t.need(study.signature(json.loads(packed)) == info["input_sha256"], "round trip")
            stem = g + "-" + str(index)
            subset[key] = dict(stem=stem, input_sha256=info["input_sha256"],
                               output_sha256=info["output_sha256"], count=len(expected),
                               lines=t.digest(lines), packed=t.digest(packed))
            if root is not None:
                (root / stem).write_bytes(lines)
        t.need(len(subset) == study.SIZE[g] and subset.keys() == source["cases"].keys(), g)
    if root is not None:
        t.save(root / "inputs.json", items)
    return items


def seed(worker):
    return str(239779 + worker * 7919)


def rotate(values, distance):
    shift = distance % len(values)
    return values[shift:] + values[:shift]


def schedule(items, worker):
    for group in rotate(GROUPS, worker):
        keys = sorted(items[group])
        for key in rotate(keys, worker * 7):
            n = keys.index(key)
            for clock in rotate(CLOCKS, worker + n):
                first = (worker + n + CLOCKS.index(clock)) % 2
                a, b = NAMES[first], NAMES[1-first]
                yield group, key, clock, [a, b, a, b, b, a]


def observe(name, clock, native, lib, payload, expected, info):
    if clock == "Pipeline":
        rows = None
    else:
        rows = json.loads(payload)
        if clock == "Warm":
            encode = native().encode if name == "A" else lib.dumps
            t.need(list(map(encode, rows)) == expected, "warm comparison")
            del encode
    gc.collect(0)
    start = perf_counter_ns()
    if rows is None:
        rows = lib.loads(payload)
    encode = native().encode if name == "A" else lib.dumps
    result = list(map(encode, rows))
    del encode
    if clock == "Pipeline":
        del rows
    elapsed = perf_counter_ns() - start
    t.need(result == expected and all(type(x) is bytes for x in result), "wrong output")
    if clock != "Pipeline":
        t.need(study.signature(rows) == info["input_sha256"], "mutated input")
    return elapsed


def child(root, index, binary):
    import orjson
    t.need(orjson.__version__ == VERSION and platform.python_implementation() == "CPython"
           and sys.version_info[:2] == (3, 13), "runtime")
    t.need(not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == seed(index),
           "worker hash seed")
    spec = util.spec_from_file_location("_fastobjects", binary)
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    items = t.read(root / "inputs.json")
    rows = []
    gc.collect()
    for group, key, clock, order in schedule(items, index):
        info = items[group][key]
        lines = (root / info["stem"]).read_bytes()
        expected = lines.split(b"\n")
        packed = b"[" + b",".join(expected) + b"]"
        t.need(t.digest(lines) == info["lines"] and len(expected) == info["count"] and
               t.digest(packed) == info["packed"] and t.digest(b"".join(expected)) ==
               info["output_sha256"], "changed input files")
        t.need(study.signature(orjson.loads(packed)) == info["input_sha256"], "decode values")
        times = [observe(name, clock, module.make, orjson, packed, expected, info) for name in order]
        rows.append(dict(group=group, key=key, clock=clock, order=order, ns=times,
                         checked=info["output_sha256"]))
    return dict(index=index, seed=seed(index), library=orjson.__version__, rows=rows)


def verify(record):
    t.need(t.fingerprint({k: v for k, v in record.items() if k != "sha256"}) == record["sha256"],
           "digest")
    items = prepare()
    t.need(record["sources"] == pins() and record["items"] == items and
           record["python"].startswith("3.13.") and record["implementation"] == "CPython"
           and len(bytes.fromhex(record["binary"])) == 32, "metadata")
    for index, worker in zip(range(COUNT), record["workers"], strict=True):
        t.need(worker["seed"] == seed(index) and worker["index"] == index
               and worker["library"] == VERSION, "worker")
        for row, design in zip(worker["rows"], schedule(items, index), strict=True):
            group, key, clock, order = design
            t.need([row[k] for k in ("group", "key", "clock", "order")] == list(design)
                   and row["checked"] == items[group][key]["output_sha256"], "schedule")
            t.need(len(row["ns"]) == 6 and all(type(v) is int and v > 0 for v in row["ns"]), "time")
    return record


def pairs(record):
    values = {}
    for w in record["workers"]:
        for row in w["rows"]:
            group, key, clock = row["group"], row["key"], row["clock"]
            scored = list(zip(row["order"], row["ns"]))[2:]
            means = [sum(x for method, x in scored if method == m) / 2 for m in NAMES]
            values.setdefault((group, clock, key), []).append(tuple(means))
    return values


def totals(data, group, clock):
    streams = [p for (g, c, _), p in data.items() if (g, c) == (group, clock)]
    return [(sum(a for a, b in worker), sum(b for a, b in worker))
            for worker in zip(*streams, strict=True)]


def run(root, check):
    items = prepare(root)
    binary = t.module(BASE, "build.py").build("A", root / "lib")
    rec = dict(implementation=platform.python_implementation(), python=platform.python_version(),
               system=platform.system(), machine=platform.machine(), sources=pins(), items=items,
               binary=t.digest(binary.read_bytes()), workers=[])
    for i in range(1 if check else COUNT):
        print("worker", i, file=sys.stderr, flush=True)
        command = [sys.executable, "-B", str(Path(__file__).resolve()), "--worker", str(i),
                   "--root", str(root), "--binary", str(binary)]
        out = subprocess.check_output(command, cwd=root,
                                      env=dict(os.environ, PYTHONHASHSEED=seed(i)))
        rec["workers"].append(json.loads(out))
    rec["sha256"] = t.fingerprint(rec)
    if not check:
        verify(rec)
    return rec


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--worker", type=int, help=argparse.SUPPRESS)
    action.add_argument("--check", action="store_true")
    action.add_argument("--measure", type=Path)
    action.add_argument("--verify", type=Path)
    parser.add_argument("--binary", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--root", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker is not None:
        print(json.dumps(child(args.root, args.worker, args.binary)))
    elif args.verify:
        data = pairs(verify(t.read(args.verify)))
        for g in GROUPS:
            for clock in CLOCKS:
                ratios = [b/a for a, b in totals(data, g, clock)]
                print(g, clock, median(ratios), min(ratios), max(ratios), sum(x > 1 for x in ratios))
    else:
        if args.measure and args.measure.exists():
            parser.error("choose a new output file")
        with TemporaryDirectory() as folder:
            result = run(Path(folder).resolve(), args.check)
            if args.measure:
                t.save(args.measure, result)
            else:
                print("One unscored worker matched both groups on all three clocks.")


if __name__ == "__main__":
    main()
