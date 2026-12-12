"""Measure fixed-label JSON documents across specialist, general and native writers."""
from __future__ import annotations

import argparse
import gc
import json
import os
from pathlib import Path
import platform
import re
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
PIPE = HERE.parent
ROOT = PIPE.parents[1]
sys.path[:0] = [str(PIPE), str(PIPE / "matched"), str(ROOT)]
import trial as app
from trial import writers, t
import measure as matched
from speedups import EditGraph, FixedRows

SEEDS = (392699, 665953)
FAMILIES = "IJKLMNOPQRS"
SCALAR = ("Special", "Whole", "Unchanged", "Checked", "Trusted", "Template", "Quick", "Native")
APPS = ("Fast", "Whole", "Checked", "Trusted", "Template", "Native", "Graph", "GraphNative")
GROUPS = ("test", "views", "apps")


def methods(group):
    t.need(group in GROUPS, "study group")
    return APPS if group == "apps" else SCALAR


def orders(group, key):
    names = dict(zip(app.METHODS, methods(group), strict=True))
    return [[names[m] for m in row] for row in app.orders(key)]


def pins():
    paths = ("compare.py", "PLAN.md", "native/rows.c", "native/build.py", "template/candidate.py",
             "audit/check.py", "H/audit.py", "../package/real/workload.py", "../package/compare.py",
             "../package/sources.json", "../package/py313.json", "../package/py315.json")
    known = t.read(PIPE / "package/sources.json")
    for k, digest in known.items():
        t.need(t.digest((PIPE / "package" / k).read_bytes()) == digest, k)
    return {**{f: t.digest((HERE / f).read_bytes()) for f in paths},
            **{"../package/" + k: v for k, v in known.items()}}


def sources(group):
    known = pins()
    t.need(known == t.read(HERE / "sources.json"), "frozen methods")
    if group == "test":
        for label in FAMILIES:
            k = label + "/stream.py"
            known[k] = t.digest((HERE / k).read_bytes())
    return known


def native(directory):
    build = t.module(HERE, "native/build.py").build
    audit = t.module(HERE, "audit/check.py")
    start = perf_counter_ns()
    binary = build(directory)
    stop = perf_counter_ns()
    begin = perf_counter_ns()
    make = audit.load(binary)
    loaded = perf_counter_ns()
    info = dict(build_ns=stop-start, load_ns=loaded-begin, binary_sha256=t.digest(binary.read_bytes()))
    return make, info


def signature(names, frames):
    return t.digest(ascii((names, frames)).encode("ascii"))


def scalar_spec(names, frames, expected):
    return dict(frames=len(frames), width=len(names), bytes=sum(map(len, expected)),
                changed=sum(sum(x != y for x, y in zip(a, b, strict=True))
                            for a, b in zip(frames, frames[1:])),
                same=sum(a == b for a, b in zip(frames, frames[1:])),
                input_sha256=signature(names, frames), output_sha256=t.digest(b"".join(expected)))


def scalar_cases(group):
    if group == "views":
        for key, (labels, frames) in t.module(HERE, "../package/real/workload.py").cases().items():
            expected = [(json.dumps(sorted(zip(labels, values)), ensure_ascii=True,
                                    separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")
                        for values in frames]
            yield key, labels, frames, writers.Whole, expected
        return
    validate = t.module(HERE, "H/audit.py").validate
    for group_id in FAMILIES:
        generate = t.module(HERE, group_id + "/stream.py").cases
        for seed in SEEDS:
            items = generate(seed)
            t.need(type(items) is dict and len(items) == 2, group_id)
            for name, sample in sorted(items.items()):
                t.need(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name), name)
                expected = validate(sample)
                yield f"{group_id}/{name}/{seed}", *sample, expected


def scalar_binder(names, special, template, extension):
    constructors = dict(Special=special, Whole=writers.Whole, Unchanged=writers.Unchanged,
                        Checked=FixedRows, Trusted=FixedRows, Template=template, Quick=template,
                        Native=extension)

    def bind(method):
        obj = constructors[method](names)
        return obj.encode_trusted if method in ("Trusted", "Quick") else obj.encode
    return bind


def application_binder(case, make, template, extension):
    initial, nodes, targets, labels, _ = case

    def bind(method):
        if method in ("Fast", "Whole"):
            return make("Fast" if method == "Fast" else "HandWhole", case)
        if method in ("Graph", "GraphNative"):
            step = EditGraph(initial, nodes, targets).apply
        else:
            step = make("HandRaw", case)
        if method == "Native" or method == "GraphNative":
            encode = extension(labels).encode
        elif method == "Template":
            encode = template(labels).encode
        elif method == "Trusted":
            encode = FixedRows(labels).encode_trusted
        else:
            encode = FixedRows(labels).encode
        return lambda edits: encode(step(edits))
    return bind


def samples(group, extension):
    template = t.module(HERE, "template/candidate.py").make
    if group == "apps":
        for key, case, make, info, expected, _ in matched.samples():
            yield (key, case[-1], expected, info, application_binder(case, make, template, extension),
                   lambda c=case: app.signature(c))
    else:
        for key, names, frames, special, expected in scalar_cases(group):
            yield (key, frames, expected, scalar_spec(names, frames, expected),
                   scalar_binder(names, special, template, extension),
                   lambda n=names, f=frames: signature(n, f))


def timed(frames, bind, method):
    inputs = iter(frames)
    a = perf_counter_ns()
    step = bind(method)
    first = step(next(inputs))
    b = perf_counter_ns()
    results = [first]
    results.extend(map(step, inputs))
    del step
    return [b-a, perf_counter_ns()-a], results


def check(replies, expected, signature_fn, info, key, method):
    t.need(len(replies) == len(expected), (key, method, "frame count"))
    for j, (reply, answer) in enumerate(zip(replies, expected)):
        t.need(type(reply) is bytes and reply == answer, (key, method, j, "reply differs"))
    t.need(signature_fn() == info["input_sha256"], (key, method, "input mutation"))


def collect(group, make, build):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173")
    record = dict(group=group, python=platform.python_version(), machine=platform.machine(),
                  implementation=platform.python_implementation(), system=platform.system(),
                  sources=sources(group), build=build, hash_seed=t.HASH_SEED, cases={})
    for key, frames, expected, info, bind, signature_fn in samples(group, make):
        print(group, key, file=sys.stderr, flush=True)
        gc.collect()
        rounds = []
        for order in orders(group, key):
            times = {}
            for method in order:
                gc.collect(0)
                times[method], answers = timed(frames, bind, method)
                check(answers, expected, signature_fn, info, key, method)
                del answers
            rounds.append(dict(order=order, checked=info["output_sha256"], ns=times))
        record["cases"][key] = dict(info=info, rounds=rounds)
    record["sha256"] = t.fingerprint(record)
    return verify(record)


def verify(data, extension=None):
    t.need(data["sha256"] == t.fingerprint({k: v for k, v in data.items() if k != "sha256"}),
           "record digest")
    group = data["group"]
    labels = methods(group)
    t.need(data["sources"] == sources(group) and data["hash_seed"] == t.HASH_SEED, "source pins")
    for k in ("python", "system", "machine", "implementation"):
        t.need(type(data[k]) is str and data[k], k)
    n = {"test": 44, "views": 8, "apps": 22}[group]
    t.need(len(data["cases"]) == n, "case count")
    build = data["build"]
    for k in ("build_ns", "load_ns"):
        t.need(type(build[k]) is int and build[k] > 0, k)
    t.need(re.fullmatch("[a-f0-9]{64}", build["binary_sha256"]), "extension digest")
    for key, frames, expected, info, bind, signature_fn in samples(group, extension):
        item = data["cases"][key]
        t.need(t.wire(info) == t.wire(item["info"]), (key, "inputs or outputs"))
        for row, order in zip(item["rounds"], orders(group, key), strict=True):
            t.need(row["order"] == order and set(row["ns"]) == set(labels)
                   and row["checked"] == info["output_sha256"], (key, "schedule"))
            for early, total in row["ns"].values():
                t.need(type(early) is type(total) is int and 0 < early < total, "clocks")
        if extension is not None:
            for method in labels:
                check(list(map(bind(method), frames)), expected, signature_fn, info, key, method)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--measure", choices=GROUPS)
    mode.add_argument("--verify", type=Path, nargs="+")
    mode.add_argument("--replay", type=Path, nargs="+")
    mode.add_argument("--audit", action="store_true")
    parser.add_argument("--out", type=Path)
    opts = parser.parse_args()
    if opts.freeze:
        print(json.dumps(pins(), indent=2, sort_keys=True))
    elif opts.verify:
        for f in opts.verify:
            verify(t.read(f))
            print("Verified", f.name)
    else:
        if opts.measure and (not opts.out or opts.out.exists()):
            parser.error("choose a new --out path")
        with TemporaryDirectory(prefix="fixed-rows-") as tmp:
            make, build = native(Path(tmp))
            if opts.audit:
                exercise = t.module(HERE, "audit/check.py").exercise
                template = t.module(HERE, "template/candidate.py").make
                for label, factory in (("package", FixedRows), ("template", template), ("native", make)):
                    print(label, exercise(factory), flush=True)
            elif opts.replay:
                for f in opts.replay:
                    verify(t.read(f), make)
                    print("Replayed", f.name)
            else:
                t.save(opts.out, collect(opts.measure, make, build))


if __name__ == "__main__":
    main()
