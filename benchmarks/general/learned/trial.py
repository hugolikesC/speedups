"""Balanced, fresh-program comparison of selected and learned memoization keys."""
import argparse
from collections import Counter
from functools import lru_cache
import gc
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
from random import Random
import re
import sys
from time import perf_counter_ns
import tracemalloc

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scenarios as apps


def need(ok, what):
    if not ok:
        raise ValueError(what)


SUBJECT = "../ideas/CL/experiment.py"
CL_SHA = "da6fdf5e0ea213ee5f3c6682c6fd2b1749406c4fe41e90e8cbc28fde5a53ea01"
FILES = (SUBJECT, "PLAN.md", "trial.py", "scenarios.py", "check.py", "tables.py")
METHODS = ("Direct", "Payload", "Hand", "CL")
SEEDS = (601317, 984703)
HASH_SEED = "349001"
LIMIT = 64
FIELDS = ("probes", "fields", "forwarded", "stores", "write_fields",
          "builds", "drops", "evicted", "wide", "bypass")


def digest(data):
    return sha256(data).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fingerprint(value):
    return digest(wire(value))


def pins():
    return {f: digest((HERE / f).read_bytes()) for f in FILES}


need(digest((HERE / SUBJECT).read_bytes()) == CL_SHA, "CL source changed")
spec = importlib.util.spec_from_file_location("learned_subject", HERE / SUBJECT)
cl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cl)
need(cl._CAPACITY == LIMIT, "different capacities")


def counted(fn, stats):
    def observe(*args):
        stats["calls"] += 1
        return fn(*args)
    return observe


def build(method, name, catalog, stats=None):
    """Bind a fresh program. Keep a separate cache reference for inspection."""
    cache = None

    def attach(inner):
        nonlocal cache
        if stats is not None:
            inner = counted(inner, stats)
        if method == "Hand":
            cache = inner = lru_cache(LIMIT)(inner)
        return inner

    step = apps.BIND[name](catalog, attach)
    if method == "Payload":
        cache = step = lru_cache(LIMIT)(step)
    elif method == "CL":
        cache = step = cl.Reuse(step, stats)
    return step, cache


def execute(step, rows):
    return [(event, step(row)) for event, row in rows]


def equal(x, y):
    if type(x) is not type(y):
        return False
    if type(x) is tuple:
        return len(x) == len(y) and all(equal(a, b) for a, b in zip(x, y))
    return x == y


def compare(got, expected, label):
    need(type(got) is list and len(got) == len(expected), (label, "length or type"))
    for i, (x, y) in enumerate(zip(got, expected)):
        need(equal(x, y), (label, "answer", i))


def orders(label):
    rng = Random(int(digest(label.encode())[:16], 16))
    result = [list(METHODS)]
    for _ in range(2):
        block = [[METHODS[(j + i) % 4] for i in (0, 1, 3, 2)] for j in range(4)]
        rng.shuffle(block)
        result.extend(block)
    return result


def timed(method, name, catalog, events):
    rows = [(k, tuple(list(row))) for k, row in events]
    gc.collect(0)
    start = perf_counter_ns()
    step, cache = build(method, name, catalog)
    built = perf_counter_ns()
    answers = execute(step, rows)
    del step, cache
    closed = perf_counter_ns()
    return [closed - start, built - start], answers


def rounds(label, name, catalog, events, expected):
    gc.collect()
    order = orders(label)
    ns = {m: [] for m in METHODS}
    for i, row in enumerate(order):
        for m in row:
            elapsed, result = timed(m, name, catalog, events)
            compare(result, expected, (label, m, i))
            del result
            if i:
                ns[m].append(elapsed)
    return dict(order=order, ns=ns)


def memory(method, name, catalog, events, expected):
    gc.collect()
    need(not tracemalloc.is_tracing(), "tracing already active")
    tracemalloc.start(1)
    try:
        step, cache = build(method, name, catalog)
        got = execute(step, events)
        live, peak = tracemalloc.get_traced_memory()
        del step, cache
        after = tracemalloc.get_traced_memory()[0]
    finally:
        tracemalloc.stop()
    compare(got, expected, (method, "allocation pass"))
    return dict(live=live, peak=peak, after=after)


def work(method, name, catalog, events, expected):
    stats = Counter()
    step, cache = build(method, name, catalog, stats)
    got = execute(step, events)
    n = len(events)
    calls = stats["calls"]
    counts = dict(calls=calls, hits=n-calls)
    if method == "CL":
        counts.update((f, stats[f]) for f in FIELDS)
        counts["entries"] = cache.size
        need(cache.size == sum(len(table) for _, table in cache.paths.values()) <= LIMIT
             and len(cache.paths) <= 2 and 0 <= cache.size == stats["stores"] - stats["evicted"]
             and calls == stats["stores"] + stats["wide"] + stats["bypass"]
             and n - calls <= stats["probes"] <= 2 * (n - stats["bypass"]),
             "learned cache accounting")
    elif method == "Direct":
        need(calls == n, "direct calls")
    else:
        info = cache.cache_info()
        need(info.maxsize == LIMIT and info.misses == calls and info.hits == n-calls,
             "LRU accounting")
        counts.update(entries=info.currsize, evicted=calls-info.currsize)
    del step, cache
    compare(got, expected, (method, "counted"))
    return counts


def streams():
    for name in apps.SIZES:
        for seed in SEEDS:
            catalog, events = apps.generate(name, seed)
            expected = apps.oracle(name, catalog, events)
            select = apps.BIND[name](catalog, lambda _: lambda *args: args)
            info = dict(rows=len(events), width=len(events[0][1]),
                        payloads=len({row for _, row in events}),
                        keys=len({select(row) for _, row in events}),
                        input_sha256=fingerprint([catalog, events]),
                        output_sha256=fingerprint(expected))
            yield f"{name}/{seed}", name, catalog, events, expected, info


def header():
    return dict(schema="learned-keys-v1", sources=pins(), seeds=list(SEEDS), capacity=LIMIT)


def seal(record):
    return dict(record=record, sha256=fingerprint(record))


def measure():
    need(os.getenv("PYTHONHASHSEED") == HASH_SEED and not sys.flags.ignore_environment,
         f"use PYTHONHASHSEED={HASH_SEED} without -I or -E")
    need(sys.implementation.name == "cpython" and getattr(sys, "_is_gil_enabled", lambda: True)()
         and sys.version_info[:2] in ((3, 13), (3, 15)) and gc.isenabled()
         and not tracemalloc.is_tracing(), "use normal GIL CPython 3.13 or 3.15")
    runtime = dict(os=platform.system(), machine=platform.machine(),
                   python=platform.python_version(), hash_seed=HASH_SEED)
    cases = {}
    for label, name, cat, rows, expected, info in streams():
        print(label, file=sys.stderr, flush=True)
        cases[label] = dict(info=info, **rounds(label, name, cat, rows, expected))
    for label, name, cat, rows, expected, info in streams():
        r = cases[label]
        need(r["info"] == info, "unstable regeneration")
        r["work"] = {m: work(m, name, cat, rows, expected) for m in METHODS}
        r["memory"] = {m: memory(m, name, cat, rows, expected) for m in METHODS}
    return seal(dict(plan=header(), runtime=runtime, cases=cases))


def verify(blob, replay=False):
    record = blob["record"]
    need(set(blob) == {"record", "sha256"} and fingerprint(record) == blob["sha256"], "checksum")
    need(set(record) == {"plan", "runtime", "cases"} and wire(record["plan"]) == wire(header()),
         "plan or source mismatch")
    env = record["runtime"]
    need(set(env) == {"os", "machine", "python", "hash_seed"} and env["hash_seed"] == HASH_SEED
         and all(re.fullmatch(r"[A-Za-z0-9_.-]+", s) for s in env.values())
         and re.fullmatch(r"3\.(13|15)\.\d+", env["python"]), "platform")
    seen = set()
    for label, name, cat, rows, expected, info in streams():
        row = record["cases"][label]
        need(label not in seen and set(row) == {"order", "info", "work", "memory", "ns"}
             and row["order"] == orders(label) and wire(row["info"]) == wire(info), label)
        seen.add(label)
        for field in ("ns", "work", "memory"):
            need(set(row[field]) == set(METHODS), (label, field))
        for m in METHODS:
            ns = row["ns"][m]
            need(type(ns) is list and len(ns) == 8, (label, m, "pass count"))
            for pair in ns:
                need(type(pair) is list and len(pair) == 2 and type(pair[0]) is type(pair[1]) is int
                     and 0 < pair[1] <= pair[0], (label, m, "timing"))
            mem = row["memory"][m]
            need(set(mem) == {"live", "peak", "after"}
                 and all(type(v) is int and v > 0 for v in mem.values())
                 and mem["live"] <= mem["peak"], (label, m, "memory"))
            counts = work(m, name, cat, rows, expected)
            need(wire(counts) == wire(row["work"][m]), (label, m, "callback counts"))
            if replay:
                step, cache = build(m, name, cat)
                got = execute(step, rows)
                del step, cache
                compare(got, expected, (label, m, "plain replay"))
    need(seen == set(record["cases"]) and len(seen) == len(SEEDS)*len(apps.SIZES), "cases")
    return record


def unique(pairs):
    result = dict(pairs)
    need(len(result) == len(pairs), "duplicate JSON key")
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--measure", action="store_true")
    action.add_argument("--verify", nargs="+", type=Path)
    action.add_argument("--replay", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not __debug__ or args.measure != bool(args.out) or (args.out and args.out.exists()):
        parser.error("enable checks and pass a fresh --out path only for --measure")
    if args.measure:
        blob = measure()
        verify(blob)
        with args.out.open("x", encoding="utf-8") as stream:
            json.dump(blob, stream, indent=2)
            stream.write("\n")
    else:
        for path in args.verify or args.replay:
            verify(read(path), bool(args.replay))
            print("Verified" if args.verify else "Replayed", path.name)


if __name__ == "__main__":
    main()
