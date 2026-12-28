"""Time equal, complete Python jobs using a balanced three-method protocol."""
from __future__ import annotations

import argparse
import gc
from itertools import permutations
from pathlib import Path
from random import Random
import re
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import edit_trials as e
from edit_trials import t

SEEDS = (361091, 724763)
VISIBLE = (1, 2)
KINDS = ("first", "second", "third", "adverse")
METHODS = ("direct", "strong", "optimized")
LETTERS = tuple((chr(64 + (i-1)//26) if i > 26 else "") + chr(65 + (i-1)%26)
                for i in range(1, 100))


def orders(key):
    rows = list(permutations(METHODS))
    Random(int(t.digest(key.encode("ascii"))[:16], 16)).shuffle(rows)
    return [list(row) for row in rows]


def native_shape(value, depth=0):
    """Reject subclasses, floats, and mutable structures at any depth."""
    t.need(depth <= 12, "value depth")
    kind = type(value)
    if kind is tuple:
        for item in value:
            native_shape(item, depth+1)
    elif kind is int:
        t.need(value.bit_length() <= 256, "integer width")
    elif kind is str:
        t.need(value.isascii(), "text alphabet")
    else:
        t.need(value is None or kind is bool or kind is bytes, "immutable value")


def stamp(value):
    native_shape(value)
    literal = ascii(value).encode("ascii")
    t.need(len(literal) <= 1048576, "literal exceeds one MiB")
    return literal


def fresh(value, memo):
    """Keep explicit sharing within a job, isolating cached buffer hashes between calls."""
    k = id(value)
    if k in memo:
        return memo[k]
    if type(value) is tuple:
        result = tuple(fresh(item, memo) for item in value)
    elif type(value) is bytes:
        result = memoryview(value).tobytes()
    elif type(value) is str:
        result = value.encode("ascii").decode("ascii")
    else:
        result = value
    memo[k] = result
    return result


def run(key, module, payload, clock):
    original = stamp(payload)
    expected = None
    replies = []
    methods = {name: getattr(module, name) for name in METHODS}
    rows = orders(key) if clock else []
    times = []
    for i, order in enumerate((METHODS, *rows)):
        samples = {}
        for name in order:
            arg = fresh(payload, {})
            make = methods[name]
            if clock:
                gc.collect(0)
                start = perf_counter_ns()
                value = make(arg)
                elapsed = perf_counter_ns() - start
                t.need(elapsed > 0, "clock resolution")
                samples[name] = elapsed
            else:
                value = make(arg)
            if expected is None:
                expected = stamp(value)
            t.need(stamp(value) == expected, (key, name, "wrong complete answer"))
            t.need(stamp(arg) == original, (key, name, "input"))
            replies.append(value)
            del arg, value
        if i:
            times.append(samples)
    for value in replies:
        t.need(stamp(value) == expected, "earlier reply changed")
    t.need(stamp(payload) == original, "changed source")
    result = dict(input=t.digest(original), output=t.digest(expected),
                  input_literal_bytes=len(original), output_literal_bytes=len(expected))
    if clock:
        result.update(order=rows, ns=times)
    return result


def headings(module):
    labels = module.label()
    t.need(type(labels) is tuple and len(labels) == len(set(labels)) == 4 and
           all(type(s) is str and s.isascii() and s.isprintable() and 1 <= len(s) <= 80
               for s in labels), "four application labels")
    return list(labels)


def program(folder, name, seeds, action):
    mod = t.module(Path(folder), "trial.py")
    markers = headings(mod)
    cases = {}
    for seed in seeds:
        workload = mod.cases(seed)
        t.need(type(workload) is dict and tuple(workload) == KINDS, (name, "workload labels"))
        for kind, payload in workload.items():
            key = f"{name}/{kind}/{seed}"
            if action == "verify":
                raw = stamp(payload)
                case = dict(input=t.digest(raw), input_literal_bytes=len(raw))
            else:
                case = run(key, mod, payload, action == "measure")
            cases[key] = case
    t.need(headings(mod) == markers, "changed labels")
    for kind in KINDS:
        t.need(len({cases[f"{name}/{kind}/{s}"]["input"] for s in seeds}) == len(seeds),
               (name, kind, "identical seeds"))
    return dict(labels=markers, cases=cases)


def sources():
    return e.pins(HERE, ["PLAN.md", "trial.py", "../edit_trials.py", "../sequence_trials.py"])


def directory(code):
    t.need(code in LETTERS, "study code")
    return HERE / "programs" / code


def freeze(code):
    folder = directory(code)
    raw = e.pins(folder, ["trial.py", "README.md", "check.py"])
    t.save(folder / "sources.json", dict(code=code, common=sources(), program=raw))


def pins(code):
    folder = directory(code)
    manifest = dict(code=code, common=sources(),
                    program=e.pins(folder, ["trial.py", "README.md", "check.py"]))
    t.need(t.read(folder/"sources.json") == manifest, "changed sources")
    return manifest


def measure(code):
    env = e.platform_info()
    locked = pins(code)
    result = program(directory(code), code, SEEDS, "measure")
    t.need(pins(code) == locked, "source changed during recording")
    return e.seal(dict(format=1, runtime=env, sources=locked, **result))


def verify(data, action="verify"):
    record = e.unseal(data)
    code = record["sources"]["code"]
    t.need(set(record) == {"format", "runtime", "sources", "labels", "cases"}
           and record["format"] == 1 and record["sources"] == pins(code), "header")
    e.check_platform(record["runtime"])
    expected = program(directory(code), code, SEEDS, action)
    t.need(record["labels"] == expected["labels"] and
           record["cases"].keys() == expected["cases"].keys(), "program")
    for key, other in expected["cases"].items():
        row = record["cases"][key]
        t.need(set(row) == {"input", "output", "input_literal_bytes", "output_literal_bytes",
                           "order", "ns"} and all(t.wire(row[k]) == t.wire(v)
                                                 for k, v in other.items()), key + " evidence")
        t.need(re.fullmatch(r"[0-9a-f]{64}", row["output"]) and
               type(row["output_literal_bytes"]) is int and
               0 < row["output_literal_bytes"] <= 1048576, "output")
        t.need(row["order"] == orders(key) and type(row["ns"]) is list and len(row["ns"]) == 6
               and all(set(sample) == set(METHODS) and
                       all(type(v) is int and v > 0 for v in sample.values())
                       for sample in row["ns"]), key + " clocks")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for flag in ("check", "measure", "freeze"):
        mode.add_argument("--"+flag, choices=LETTERS)
    for flag in ("verify", "replay"):
        mode.add_argument("--"+flag, type=Path, nargs="+")
    parser.add_argument("--check-directory", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not __debug__ or bool(args.measure) != bool(args.out) or args.check_directory and not args.check:
        parser.error("enable checks, pair --out with --measure and --check-directory with --check")
    if args.freeze:
        freeze(args.freeze)
    elif args.check:
        folder = args.check_directory or directory(args.check)
        result = program(folder, args.check, VISIBLE, "check")
        print(args.check, t.fingerprint(result), "eight visible jobs agree")
    elif args.measure:
        if args.out.exists():
            parser.error("output already exists")
        result = measure(args.measure)
        verify(result)
        t.save(args.out, result)
        print(args.measure, result["sha256"])
    else:
        for path in args.replay or args.verify:
            record = verify(t.read(path), "replay" if args.replay else "verify")
            print(record["sources"]["code"], path.name, "checked")


if __name__ == "__main__":
    main()
