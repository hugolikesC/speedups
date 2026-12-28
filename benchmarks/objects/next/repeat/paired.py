"""Repeat the fixed UTF-8 decision in three conditions across 18 fresh processes."""
from __future__ import annotations

import argparse
import gc
from itertools import permutations
import json
import os
from pathlib import Path
import platform
import re
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import compare as study
from compare import first, t
from writers import build_one, load

COUNT = 18
GROUPS = ("sealed", "documents")
CLOCKS = ("Fresh", "Warm", "Pipeline")
NAMES = ("Joint", "A", "orjson")
VERSION = first.EXTERNAL["orjson"]


def pins():
    files = ("PLAN.md", "paired.py", "../choice.json", "../sealed.json", "../documents.json",
             "../compare.py", "../writers.py", "../../A/objects.c", "../../joint/objects.c",
             "../../build.py", "../../trial.py", "../../../sequence_trials.py")
    return {p: t.digest((HERE / p).read_bytes()) for p in files}


def prepare(root=None):
    t.need(study.selection("sealed")["selected"] == NAMES[0], "selection")
    items = {}
    for g in GROUPS:
        source = t.read(BASE / (g + ".json"))
        t.need(source["sha256"] == t.fingerprint({k: v for k, v in source.items() if k != "sha256"})
               and source["group"] == g and source["sources"] == study.evidence(g)
               and source["choice"] == study.selection(g), "source")
        rows = items[g] = {}
        for i, (key, _, expected, info) in enumerate(study.samples(g)):
            rec = source["cases"][key]
            t.need(rec["info"] == info and "orjson" not in rec["excluded"], "compatibility")
            # Compact JSON escapes every literal newline. Use one record per line on disk.
            lines = b"\n".join(expected)
            payload = b"[" + b",".join(expected) + b"]"
            t.need(first.signature(json.loads(payload)) == info["input_sha256"], "round trip")
            stem = g + "-" + str(i)
            rows[key] = dict(stem=stem, input_sha256=info["input_sha256"],
                             output_sha256=info["output_sha256"], count=len(expected),
                             lines=t.digest(lines), payload=t.digest(payload))
            if root is not None:
                (root / stem).write_bytes(lines)
        t.need(len(rows) == study.GROUPS[g] and rows.keys() == source["cases"].keys(), g)
    if root is not None:
        t.save(root / "inputs.json", items)
    return items


def seed(i):
    return str(209563 + i * 4999)


def rotate(items, offset):
    i = offset % len(items)
    return items[i:] + items[:i]


def schedule(items, worker):
    orders = list(permutations(NAMES))
    for group in rotate(GROUPS, worker):
        keys = sorted(items[group])
        for key in rotate(keys, worker * 3):
            j = keys.index(key)
            for clock in rotate(CLOCKS, worker + j):
                position = (worker + j + CLOCKS.index(clock)) % 6
                # Rotate the last warm-up independently from the first scored method.
                unscored = orders[(position + 2) % 6]
                forward = orders[position]
                yield group, key, clock, list(unscored + forward + forward[::-1])


def observe(name, clock, factories, lib, payload, expected, meta):
    direct = name == "orjson"
    rows = None if clock == "Pipeline" else json.loads(payload)
    if clock == "Warm":
        send = lib.dumps if direct else factories[name]().encode
        t.need(list(map(send, rows)) == expected, "warm bytes")
        del send
    gc.collect(0)
    start = perf_counter_ns()
    if rows is None:
        rows = lib.loads(payload)
    send = lib.dumps if direct else factories[name]().encode
    replies = list(map(send, rows))
    del send
    if clock == "Pipeline":
        del rows
    elapsed = perf_counter_ns() - start
    t.need(replies == expected and all(type(x) is bytes for x in replies), (name, clock))
    if clock != "Pipeline":
        t.need(first.signature(rows) == meta["input_sha256"], "input mutation")
    return elapsed


def child(root, index):
    import orjson
    t.need(orjson.__version__ == VERSION and platform.python_implementation() == "CPython"
           and sys.version_info[:2] == (3, 13), "worker runtime")
    t.need(not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == seed(index),
           "worker hash seed")
    paths = t.read(root / "libraries.json")
    factories, hashes = {}, {}
    for name in NAMES[:2]:
        path = root / paths[name]
        factories[name] = load(path, name)
        hashes[name] = t.digest(path.read_bytes())
    t.need(len({type(m()) for m in factories.values()}) == 2, "distinct modules")
    items = t.read(root / "inputs.json")
    result = []
    gc.collect()
    for group, key, clock, order in schedule(items, index):
        meta = items[group][key]
        lines = (root / meta["stem"]).read_bytes()
        expected = lines.split(b"\n")
        payload = b"[" + b",".join(expected) + b"]"
        t.need(t.digest(lines) == meta["lines"] and len(expected) == meta["count"] and
               t.digest(payload) == meta["payload"] and
               t.digest(b"".join(expected)) == meta["output_sha256"], "changed files")
        t.need(first.signature(orjson.loads(payload)) == meta["input_sha256"], "decoder")
        ns = [observe(m, clock, factories, orjson, payload, expected, meta) for m in order]
        result.append(dict(group=group, key=key, clock=clock, order=order,
                           ns=ns, checked=meta["output_sha256"]))
    return dict(index=index, seed=seed(index), library=orjson.__version__, binaries=hashes,
                rows=result)


def verify(record):
    t.need(t.fingerprint({k: v for k, v in record.items() if k != "sha256"}) == record["sha256"],
           "repeat record digest")
    items = prepare()
    t.need(record["sources"] == pins() and record["items"] == items and
           record["python"].startswith("3.13.") and record["implementation"] == "CPython" and
           set(record["binaries"]) == set(NAMES[:2]) and
           all(re.fullmatch("[a-f0-9]{64}", h) for h in record["binaries"].values()), "header")
    for i, worker in zip(range(COUNT), record["workers"], strict=True):
        t.need(worker["seed"] == seed(i) and worker["index"] == i and
               worker["library"] == VERSION and worker["binaries"] == record["binaries"], "worker")
        for row, design in zip(worker["rows"], schedule(items, i), strict=True):
            group, key, clock, order = design
            t.need([row[k] for k in ("group", "key", "clock", "order")] == list(design)
                   and row["checked"] == items[group][key]["output_sha256"], "schedule")
            t.need(len(row["ns"]) == 9 and all(type(v) is int and v > 0 for v in row["ns"]), "time")
    return record


def pairs(record):
    values = {}
    for worker in record["workers"]:
        for row in worker["rows"]:
            group, key, clock = row["group"], row["key"], row["clock"]
            scored = list(zip(row["order"], row["ns"], strict=True))[3:]
            means = {m: sum(n for label, n in scored if label == m)/2 for m in NAMES}
            values.setdefault((group, clock, key), []).append(means)
    return values


def totals(data, group, clock):
    parts = [runs for (g, c, _), runs in data.items() if (g, c) == (group, clock)]
    return [{m: sum(v[m] for v in worker) for m in NAMES}
            for worker in zip(*parts, strict=True)]


def run(root, check):
    prepare(root)
    paths = {m: build_one(root, m) for m in NAMES[:2]}
    t.save(root / "libraries.json", {m: str(p.relative_to(root)) for m, p in paths.items()})
    rec = dict(implementation=platform.python_implementation(), python=platform.python_version(),
               system=platform.system(), machine=platform.machine(), sources=pins(),
               items=t.read(root / "inputs.json"), workers=[],
               binaries={m: t.digest(p.read_bytes()) for m, p in paths.items()})
    for i in range(1 if check else COUNT):
        print("worker", i, file=sys.stderr, flush=True)
        command = [sys.executable, "-B", str(Path(__file__).resolve()), "--worker", str(i),
                   "--root", str(root)]
        out = subprocess.check_output(command, cwd=root, env=dict(os.environ, PYTHONHASHSEED=seed(i)))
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
    parser.add_argument("--root", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker is not None:
        print(json.dumps(child(args.root, args.worker)))
    elif args.verify:
        data = pairs(verify(t.read(args.verify)))
        for group in GROUPS:
            for clock in CLOCKS:
                rows = totals(data, group, clock)
                for m in NAMES[1:]:
                    ratios = [r[m]/r[NAMES[0]] for r in rows]
                    print(group, clock, m, median(ratios), min(ratios), max(ratios),
                          sum(x > 1 for x in ratios))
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
