"""Factor calculation and serialization apart on exactly the same input streams."""
from __future__ import annotations

import argparse
import gc
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter_ns

import export
import ports

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import trial as base
from trial import t, writers

METHODS = ("Hand", "Fast", "HandRaw", "GraphRaw", "HandWhole", "GraphWhole", "HandParts", "GraphParts")
RAW = ("HandRaw", "GraphRaw")


def pins():
    t.need(export.export() == (HERE / "ports.py").read_text(encoding="utf8"), "changed ports")
    local = ("PLAN.md", "export.py", "ports.py", "measure.py", "../sources.json",
             "../py313.json", "../py315.json")
    return {**{"../" + f: h for f, h in base.sources().items()},
            **{f: t.digest((HERE / f).read_bytes()) for f in local}}


def orders(key):
    mapping = dict(zip(base.METHODS, METHODS, strict=True))
    return [[mapping[p] for p in row] for row in base.orders(key)]


def factory(letter, make):
    app = t.module(base.HERE, letter + "/app.py")
    raw, fast = getattr(ports, "ports_" + letter)(app)

    def bind(method, case):
        initial, nodes, targets, labels, _ = case
        if method == "Hand":
            return app.direct(initial, labels).apply
        if method == "Fast":
            return fast(initial, labels).apply
        if method.startswith("Hand"):
            step = raw(initial, labels).apply
        else:
            step = make(initial, nodes, targets).apply
        if method in RAW:
            return step
        encode = (writers.Whole if method.endswith("Whole") else writers.Fragments)(labels).encode
        return lambda edits: encode(step(edits))
    return bind


def apply(method, case, bind):
    frames = iter(case[-1])
    start = perf_counter_ns()
    step = bind(method, case)
    first = step(next(frames))
    split = perf_counter_ns()
    outputs = [first]
    outputs.extend(map(step, frames))
    del step
    return [split - start, perf_counter_ns() - start], outputs


def samples():
    reference = t.read(base.HERE / "py313.json")
    t.need(base.sources() == reference["sources"], "study version changed")
    graph = base.programs()["Ordered"]
    for key, case, hand in base.streams():
        initial, nodes, targets, names, frames = case
        expected = base.audit.exercise(case, hand)
        raw = t.module(base.GRAPH, "H/audit.py").validate((initial, nodes, targets, frames))
        note = reference["cases"][key]["info"]
        t.need(note["input_sha256"] == base.signature(case)
               and note["output_sha256"] == t.digest(b"".join(expected)), key)
        info = dict(input_sha256=note["input_sha256"], output_sha256=note["output_sha256"],
                    raw_sha256=t.digest(ascii(raw).encode("ascii")), frames=len(frames),
                    targets=len(targets), bytes=note["bytes"])
        yield key, case, factory(key[0], graph), info, expected, raw


def check(method, case, info, outputs, expected, raw):
    if method in RAW:
        base.graph.compare(outputs, raw, method)
    else:
        base.match(outputs, expected, method)
    t.need(base.signature(case) == info["input_sha256"], ("input changed", method))


def trial():
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "run with PYTHONHASHSEED=280173")
    data = dict(python=platform.python_version(), implementation=platform.python_implementation(),
                machine=platform.machine(), system=platform.system(), hash_seed=t.HASH_SEED,
                sources=pins(), cases={})
    t.need(data["sources"] == t.read(HERE / "sources.json"), "unfrozen trial")
    for key, case, build, info, expected, raw in samples():
        print(key, file=sys.stderr, flush=True)
        gc.collect()
        rows = []
        for row in orders(key):
            clocks = {}
            for method in row:
                gc.collect(0)
                ns, replies = apply(method, case, build)
                check(method, case, info, replies, expected, raw)
                del replies
                clocks[method] = ns
            rows.append(dict(order=row, ns=clocks, checked=[info["output_sha256"], info["raw_sha256"]]))
        data["cases"][key] = dict(info=info, rounds=rows)
    data["sha256"] = t.fingerprint(data)
    return data


def verify(data, replay=True):
    t.need(data["sources"] == pins() == t.read(HERE / "sources.json"), "source drift")
    t.need(data["sha256"] == t.fingerprint({k: v for k, v in data.items() if k != "sha256"}), "digest")
    t.need(len(data["cases"]) == len(base.FAMILIES) * len(base.SEEDS)
           and data["hash_seed"] == t.HASH_SEED, "trial design")
    for k in ("python", "system", "machine", "implementation"):
        t.need(type(data[k]) is str and data[k], k)
    for key, case, build, info, expected, raw in samples():
        saved = data["cases"][key]
        t.need(t.wire(saved["info"]) == t.wire(info), key)
        for row, order in zip(saved["rounds"], orders(key), strict=True):
            t.need(order == row["order"] and set(row["ns"]) == set(METHODS), (key, "order"))
            t.need(row["checked"] == [info["output_sha256"], info["raw_sha256"]], "checks")
            for first, whole in row["ns"].values():
                t.need(type(first) is type(whole) is int and 0 < first < whole, "clock")
        if replay:
            for method in METHODS:
                outputs = list(map(build(method, case), case[-1]))
                check(method, case, info, outputs, expected, raw)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify", type=Path)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.freeze:
        print(json.dumps(pins(), sort_keys=True, indent=2))
    elif args.verify:
        verify(t.read(args.verify))
        print("All eight methods reproduced every answer. Checked orders and clocks.")
    elif args.smoke:
        for key, case, bind, spec, expected, raw in samples():
            for method in METHODS:
                check(method, case, spec, list(map(bind(method, case), case[-1])), expected, raw)
            print(key, flush=True)
    else:
        if args.out.exists():
            parser.error("choose an unused output path")
        recording = trial()
        verify(recording, replay=False)
        t.save(args.out, recording)
