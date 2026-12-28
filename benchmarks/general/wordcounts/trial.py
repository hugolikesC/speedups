"""Frozen whole-document vocabulary comparison. All clocks are explicit."""

import argparse
import gc
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT), str(HERE.parent / "histories")]
import controls
import histories as h
import incremental

METHODS = ("Direct", "Builtin", "Package", "Split", "Incremental")
JOB = "vocabulary/complete"
SCHEMA = "word-history-1"
HASH_SEED = "280173"
LOCK = HERE / "sources.json"
ORIGINAL = "862c2cd456e8ac38c4c749f795ffb268583a00d8427b51fd40b151cd42f72d6a"
FILES = ("trial.py", "check.py", "tables.py", "controls.py", "incremental.py",
         "PLAN.md", h.FIXTURE, "../histories/histories.py", "../histories/sources.json",
         "../histories/py313.json", "../histories/py315.json", "../../../speedups/ranking.py",
         "../../../speedups/revisions.py")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def wire(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, allow_nan=False).encode("ascii")


def digest(x):
    return sha256(wire(x)).hexdigest()


def save(path, body):
    raw = wire({"record": body, "sha256": digest(body)}) + b"\n"
    with path.open("xb") as out:
        out.write(raw)


def read(path):
    raw = path.read_bytes()
    data = json.loads(raw)
    need(type(data) is dict and data.keys() == {"record", "sha256"}
         and raw == wire(data) + b"\n" and data["sha256"] == digest(data["record"]),
         f"noncanonical file or broken checksum in {path.name}")
    return data["record"]


def manifest():
    for module, relative in ((h, "../histories/histories.py"), (controls, "controls.py"),
                             (incremental, "incremental.py"),
                             (sys.modules[h.TopK.__module__], "../../../speedups/ranking.py"),
                             (sys.modules[h.SnapshotReducer.__module__], "../../../speedups/revisions.py")):
        need(Path(module.__file__).resolve() == (HERE / relative).resolve(), "incorrect module origin")
    pins = {name: sha256((HERE / name).read_bytes()).hexdigest() for name in FILES}
    old = read(HERE / "../histories/sources.json")
    need(digest(old) == ORIGINAL, "prior source manifest")
    for name in (h.FIXTURE, "../histories/histories.py",
                 "../../../speedups/ranking.py", "../../../speedups/revisions.py"):
        need(pins[name] == old["files"][name.removeprefix("../histories/")], "prior source changed")
    return dict(schema=SCHEMA, files=pins)


def lock():
    body = read(LOCK)
    need(body == manifest(), "changed source or fixture")
    return digest(body)


def schedule():
    # Odd-order Williams design, with each row and its reverse.
    rows = []
    for i in range(5):
        row = [METHODS[(i + j) % 5] for j in (0, 1, 4, 2, 3)]
        rows.extend([row, row[::-1]])
    return [list(METHODS)] + sorted(rows, key=digest)


def workload(docs):
    """Untimed counts for the actual discovery rule. Include separator padding."""
    full = patched = identical = gaps = removed = added = padding = recounted = 0
    previous = None
    for raw in docs:
        regions = incremental._plan(previous, raw)
        if regions is None:
            full += 1
            recounted += len(raw)
        elif regions:
            patched += 1
            gaps += len(regions)
            removed += sum(b-a for a, b, p, q in regions)
            added += sum(q-p for a, b, p, q in regions)
            padding += 2 * (len(regions) - 1)
        else:
            identical += 1
        previous = raw
    return dict(recounts=full, patched=patched, identical=identical, gaps=gaps,
                recounted=recounted, removed=removed, added=added, padding=padding,
                classified_bytes=recounted + removed + added + padding)


def reference():
    docs = h.snapshots()
    vocab = tuple(sorted(set(h.NAME.findall(docs[0]))))
    need(len(vocab) == 176 and h.K == 8, "wrong vocabulary or k")
    expected = h.reference(docs)[JOB][1]["Direct"]
    inputs = digest([sha256(raw).hexdigest() for raw in docs])
    answers = digest(expected)
    for filename in ("py313.json", "py315.json"):
        previous = read(HERE / "../histories" / filename)
        row = previous["jobs"][JOB]
        need(previous["manifest"] == ORIGINAL and row["inputs"] == inputs
             and row["answers"] == dict.fromkeys(h.MAIN, answers), "prior task mismatch")
    summary = dict(snapshots=len(docs), bytes=sum(map(len, docs)), ids=len(vocab), k=h.K,
                   vocabulary=digest([w.hex() for w in vocab]), inputs=inputs, answers=answers,
                   order=schedule(), work=workload(docs))
    return summary, docs, expected


def seeded(init, docs):
    items = iter(docs)
    raw = next(items)
    names, apply = init(raw, h.K)
    yield apply(raw)
    for raw in items:
        yield apply(raw)


def run(method, docs):
    if method in h.MAIN:
        return h.run(JOB, method, docs)
    if method == "Split":
        return seeded(controls.split_from_first, docs)
    need(method == "Incremental", "method")
    return seeded(incremental.from_first, docs)


def exact(actual, expected):
    need(actual == expected and all(type(row) is tuple and all(type(i) is int for i in row)
                                    for row in actual), "wrong replies or types")


def exercise(docs, expected, timed=False):
    pairs = {m: [] for m in METHODS}
    for order in (schedule() if timed else [METHODS]):
        for method in order:
            if timed:
                gc.collect(0)
                start = perf_counter_ns()
                stream = run(method, docs)
                held = [next(stream)]
                first = perf_counter_ns()
                held.extend(stream)
                del stream
                stop = perf_counter_ns()
                pairs[method].append([stop - start, first - start])
            else:
                held = list(run(method, docs))
            exact(held, expected)
            del held
    return pairs


def environment():
    need(sys.implementation.name == "cpython" and not sys.flags.ignore_environment and
         getattr(sys, "_is_gil_enabled", lambda: True)(), "use regular GIL CPython honoring the environment")
    return dict(python=platform.python_version(), machine=platform.machine(), os=platform.system(),
                hash_seed=os.environ.get("PYTHONHASHSEED"))


def runtime(env):
    need(type(env) is dict and env.keys() == {"python", "machine", "os", "hash_seed"}
         and all(type(x) is str and x for x in env.values()) and env["hash_seed"] == HASH_SEED
         and re.fullmatch(r"3\.(13|15)\.\d+", env["python"]), "runtime or hash seed")
    return env


def validate(record, pin, info):
    need(type(record) is dict and record.keys() == {"schema", "manifest", "runtime", "input", "ns"}
         and record["schema"] == SCHEMA and record["manifest"] == pin
         and wire(info) == wire(record["input"]), "source, order, metadata or inputs")
    runtime(record["runtime"])
    ns = record["ns"]
    need(type(ns) is dict and ns.keys() == set(METHODS), "timer labels")
    for values in ns.values():
        need(type(values) is list and len(values) == len(info["order"])
             and all(type(p) is list and len(p) == 2 and type(p[0]) is type(p[1]) is int
                     and 0 < p[1] <= p[0] for p in values), "duration pair")
    return record


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    opts = cli.add_mutually_exclusive_group(required=True)
    for action in ("freeze", "check", "measure"):
        opts.add_argument("--" + action, action="store_true")
    for action in ("verify", "replay"):
        opts.add_argument("--" + action, nargs="+", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args(argv)
    if args.measure != (args.out is not None):
        cli.error("--out NEW is required only with --measure")
    if args.freeze:
        pins = manifest()
        reference()
        save(LOCK, pins)
        print("Frozen", digest(pins))
        return
    pin = lock()
    info, docs, expected = reference()
    if args.measure:
        need(not args.out.exists(), "choose a new output path")
        record = dict(schema=SCHEMA, manifest=pin, runtime=runtime(environment()), input=info,
                      ns=exercise(docs, expected, timed=True))
        save(args.out, validate(record, lock(), info))
        print("Recorded", digest(record))
    else:
        for path in (args.verify or args.replay or []):
            validate(read(path), pin, info)
        if args.check or args.replay:
            exercise(docs, expected)
        print("Verified", digest(info))


if __name__ == "__main__":
    main()
