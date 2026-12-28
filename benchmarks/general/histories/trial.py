"""Compare full source snapshots, explicit score changes and discovery from bytes."""

import argparse
import gc
from hashlib import sha256
from itertools import permutations
import json
from operator import add
import os
from pathlib import Path
import platform
import re
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import histories as h
from histories import need

SCHEMA = "source-history-1"
HASH_SEED = "280173"
FILES = ("trial.py", "histories.py", "check.py", "tables.py", "PLAN.md", h.FIXTURE,
         "../../../speedups/ranking.py", "../../../speedups/revisions.py")


def wire(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, allow_nan=False).encode("ascii")


def fingerprint(x):
    return sha256(wire(x)).hexdigest()


def seal(x):
    return {"record": x, "sha256": fingerprint(x)}


def unique(pairs):
    result = dict(pairs)
    need(len(result) == len(pairs), "duplicate JSON keys")
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def save(path, data):
    with path.open("xb") as out:
        out.write(wire(data) + b"\n")


def sources():
    for cls, name in ((h.TopK, "ranking"), (h.SnapshotReducer, "revisions")):
        actual = Path(sys.modules[cls.__module__].__file__).resolve()
        need(actual == (h.ROOT / "speedups" / (name + ".py")).resolve(),
             "use the package in this checkout")
    pins = {file: sha256((HERE / file).read_bytes()).hexdigest() for file in FILES}
    need(pins[h.FIXTURE] == h.PIN, "wrong public source history")
    return seal(dict(schema=SCHEMA, files=pins))


def lock():
    expected = sources()
    need(read(HERE / "sources.json") == expected, "changed source or fixture")
    return expected["sha256"]


def plain(x):
    return type(x) is int or (type(x) is tuple and all(map(plain, x)))


def same(actual, expected):
    need(type(actual) is list and all(map(plain, actual)) and actual == expected,
         "wrong type, order or content")


def schedule(job, methods):
    rows = [list(order) for order in permutations(methods)]
    need(len(rows) in (2, 6), "method count")
    rows.sort(key=lambda order: fingerprint([job, order]))
    rows *= 6 // len(rows)
    return [list(methods), *rows]


def diagnostics(job, data, expected):
    """Observe scan work separately, including initial indexing and any fallback."""
    count = dict(scans=0, merges=0, submitted_bytes=0)
    lines = job == "linefeeds"
    reduce = add if lines else h.merge

    def scan(raw):
        count["scans"] += 1
        count["submitted_bytes"] += len(raw)
        return h.linefeeds(raw) if lines else h.scan(raw)

    def merge(a, b):
        count["merges"] += 1
        return reduce(a, b)

    reducer = h.SnapshotReducer(scan, merge)
    held = [reducer.apply(raw) for raw in data]
    same(held if lines else [v[0] for v in held], expected)
    return count


def metadata(job, data, answers):
    if job in ("linefeeds", "keywords"):
        return diagnostics(job, data, answers["Package"])
    if job.endswith("/supplied"):
        n = len(data[0])
        sizes = list(map(len, data[1:]))
        replies = answers["Package"]
        return dict(slots=n, k=h.K, edits=sum(sizes), peak=max(sizes), empty=sizes.count(0),
                    dense=sum(4*x >= n for x in sizes),
                    different=sum(a != b for a, b in zip(replies, replies[1:])))
    return {}


def exercise(job, payload, expected, timed):
    order = schedule(job, expected)
    ns = {method: [] for method in expected}
    warm = {}
    for i, row in enumerate(order if timed else order[:1]):
        for method in row:
            if timed:
                gc.collect(0)
                start = perf_counter_ns()
                stream = h.run(job, method, payload)
                held = [next(stream)]
                first = perf_counter_ns()
                held.extend(stream)
                del stream
                stop = perf_counter_ns()
                pair = [stop - start, first - start]
                if i:
                    ns[method].append(pair)
                else:
                    warm[method] = pair
            else:
                held = list(h.run(job, method, payload))
            same(held, expected[method])
            del held
    return dict(ns=ns, warmup_ns=warm) if timed else {}


def clocks(row):
    ns, warm = row["ns"], row["warmup_ns"]
    need(type(ns) is type(warm) is dict and ns.keys() == warm.keys() == row["answers"].keys(),
         "timer labels")
    for name in ns:
        need(type(ns[name]) is list and len(ns[name]) == 6 and
             all(type(p) is list and len(p) == 2 and type(p[0]) is type(p[1]) is int
                 and 0 < p[1] <= p[0] for p in [warm[name], *ns[name]]), "duration pair")


def collect(action):
    docs = h.snapshots()
    evidence = dict(revisions=len(docs), full_bytes=sum(map(len, docs)), first=len(docs[0]),
                    last=len(docs[-1]), stream=fingerprint([sha256(d).hexdigest() for d in docs]))
    jobs = {}
    for job, (payload, answers) in h.reference(docs).items():
        info = dict(answers={key: fingerprint(reply) for key, reply in answers.items()},
                    order=schedule(job, answers), detail=metadata(job, payload, answers),
                    inputs=evidence["stream"] if payload is docs else fingerprint(payload))
        if action != "verify":
            info.update(exercise(job, payload, answers, action == "measure"))
        if action == "measure":
            clocks(info)
        jobs[job] = info
    return dict(history=evidence, sequence=list(jobs), jobs=jobs)


def environment():
    need(gc.isenabled() and sys.implementation.name == "cpython" and
         getattr(sys, "_is_gil_enabled", lambda: True)() and not sys.flags.ignore_environment
         and os.environ.get("PYTHONHASHSEED") == HASH_SEED,
         "use GIL CPython, collection enabled and PYTHONHASHSEED=280173")
    return dict(python=platform.python_version(), machine=platform.machine(),
                os=platform.system(), hash_seed=HASH_SEED)


def runtime(env):
    need(type(env) is dict and set(env) == {"python", "machine", "os", "hash_seed"} and
         all(type(v) is str and re.fullmatch("[A-Za-z0-9._-]+", v) for v in env.values())
         and env["hash_seed"] == HASH_SEED and re.fullmatch(r"3\.(13|15)\.\d+", env["python"]),
         "expected CPython 3.13 or 3.15")


def verify(data, manifest, reference):
    body = data["record"]
    need(type(body) is dict and wire(data) == wire(seal(body)), "record digest")
    need(set(body) == {"schema", "manifest", "runtime", "history", "sequence", "jobs"}
         and body["schema"] == SCHEMA and body["manifest"] == manifest
         and wire(body["history"]) == wire(reference["history"])
         and body["sequence"] == reference["sequence"] and type(body["jobs"]) is dict
         and body["jobs"].keys() == reference["jobs"].keys(), "header")
    runtime(body["runtime"])
    for key, wanted in reference["jobs"].items():
        row = body["jobs"][key]
        need(type(row) is dict and set(row) == set(wanted) | {"ns", "warmup_ns"}
             and wire({k: row[k] for k in wanted}) == wire(wanted), key + " evidence")
        clocks(row)
    return body


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = p.add_mutually_exclusive_group(required=True)
    for flag in ("freeze", "check", "measure"):
        mode.add_argument("--" + flag, action="store_true")
    for flag in ("verify", "replay"):
        mode.add_argument("--" + flag, nargs="+", type=Path, metavar="FILE")
    p.add_argument("--out", type=Path, metavar="NEW.json")
    args = p.parse_args()
    if not __debug__ or bool(args.out) != args.measure:
        p.error("enable checks and use --out exactly with --measure")
    if args.freeze:
        data = sources()
        save(HERE / "sources.json", data)
        print(data["sha256"])
        return
    manifest = lock()
    if args.measure:
        need(not args.out.exists() and not args.out.is_symlink() and args.out.parent.is_dir(),
             "choose a new file in an existing directory")
        env = environment()
        runtime(env)
        data = seal(dict(schema=SCHEMA, manifest=manifest, runtime=env, **collect("measure")))
        need(lock() == manifest, "changed source")
        save(args.out, data)
        print(data["sha256"])
    elif args.check:
        ref = collect("check")
        print(len(ref["jobs"]), "jobs checked on", ref["history"]["revisions"], "snapshots")
    else:
        ref = collect("check" if args.replay else "verify")
        for path in args.verify or args.replay:
            verify(read(path), manifest, ref)
            print(path.name, "verified")


if __name__ == "__main__":
    main()
