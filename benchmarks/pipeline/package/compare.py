"""Check complete application streams on the packaged writers and calculation engine."""
from __future__ import annotations

import argparse
import gc
import json
import os
from pathlib import Path
import platform
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "matched"))
import measure as prior
from measure import base, t
from speedups import EditGraph, FixedRows

METHODS = ("Original", "Fast", "Whole", "Fragments", "Checked", "Trusted", "Graph", "GraphTrust")


def pins():
    local = ("compare.py", "PLAN.md", "../../../speedups/fixed.py", "../../../speedups/graph.py",
             "../matched/py313.json", "../matched/py315.json", "../matched/sources.json")
    archive = prior.pins()
    t.need(archive == t.read(prior.HERE / "sources.json"), "matched files")
    return {**{"../matched/" + k: h for k, h in archive.items()},
            **{f: t.digest((HERE / f).read_bytes()) for f in local}}


def orders(key):
    mapping = dict(zip(base.METHODS, METHODS, strict=True))
    return [[mapping[p] for p in row] for row in base.orders(key)]


def factory(build):
    def bind(name, case):
        if name == "Original":
            return build("Hand", case)
        if name == "Fast":
            return build("Fast", case)
        if name == "Whole":
            return build("HandWhole", case)
        if name == "Fragments":
            return build("HandParts", case)
        initial, nodes, targets, labels, frames = case
        if name in ("Graph", "GraphTrust"):
            step = EditGraph(initial, nodes, targets).apply
        else:
            step = build("HandRaw", case)
        writer = FixedRows(labels)
        encode = writer.encode_trusted if name in ("Trusted", "GraphTrust") else writer.encode
        return lambda edits: encode(step(edits))
    return bind


def streams():
    saved = t.read(prior.HERE / "py313.json")
    t.need(saved["sources"] == prior.pins(), "previous results")
    for key, case, build, info, expected, _ in prior.samples():
        t.need(info == saved["cases"][key]["info"], "input generation")
        yield key, case, factory(build), info, expected


def check(case, info, result, expected, method):
    base.match(result, expected, method)
    t.need(base.signature(case) == info["input_sha256"], ("mutated input", method))


def run():
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173")
    data = dict(python=platform.python_version(), implementation=platform.python_implementation(),
                system=platform.system(), machine=platform.machine(), hash_seed=t.HASH_SEED,
                sources=pins(), cases={})
    t.need(data["sources"] == t.read(HERE / "sources.json"), "freeze source digests")
    for key, case, bind, spec, expected in streams():
        print(key, file=sys.stderr, flush=True)
        gc.collect()
        rounds = []
        for order in orders(key):
            clocks = {}
            for method in order:
                gc.collect(0)
                ns, replies = prior.apply(method, case, bind)
                check(case, spec, replies, expected, method)
                clocks[method] = ns
                del replies
            rounds.append(dict(order=order, ns=clocks, checked=spec["output_sha256"]))
        data["cases"][key] = dict(info=spec, rounds=rounds)
    data["sha256"] = t.fingerprint(data)
    return data


def verify(data, replay=True):
    t.need(data["sources"] == pins() == t.read(HERE / "sources.json"), "source digests")
    t.need(data["sha256"] == t.fingerprint({k: v for k, v in data.items() if k != "sha256"}),
           "record digest")
    t.need(data["hash_seed"] == t.HASH_SEED and len(data["cases"]) == len(base.FAMILIES)*2,
           "trial design")
    for k in ("python", "implementation", "system", "machine"):
        t.need(type(data[k]) is str and data[k], k)
    for key, case, bind, spec, expected in streams():
        item = data["cases"][key]
        t.need(t.wire(spec) == t.wire(item["info"]), (key, "inputs"))
        for row, order in zip(item["rounds"], orders(key), strict=True):
            t.need(row["order"] == order and set(row["ns"]) == set(METHODS)
                   and row["checked"] == spec["output_sha256"], (key, "trial order"))
            for early, total in row["ns"].values():
                t.need(type(early) is type(total) is int and 0 < early < total, "clocks")
        if replay:
            for method in METHODS:
                replies = list(map(bind(method, case), case[-1]))
                check(case, spec, replies, expected, method)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify", type=Path)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.freeze:
        print(json.dumps(pins(), sort_keys=True, indent=2))
    elif args.verify:
        verify(t.read(args.verify))
        print("Checked every program, order, clock and answer.")
    else:
        if args.out.exists():
            parser.error("choose a new file")
        data = run()
        verify(data, replay=False)
        t.save(args.out, data)
