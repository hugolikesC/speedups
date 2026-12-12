#!/usr/bin/env python3
"""Paired native and Python batch timings. No compilation unless --build is set."""
import argparse
from functools import cache
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import median
from time import perf_counter_ns, process_time_ns

from build import build

SEED = 814922
NAMES = ("map", "comp", "get", "try", "group", "cache", "direct", "reuse")
# Name, numeric input count and exact number of different keys.
CASES = (
    ("tiny", 16, 4),
    ("int-unique", 32768, 32768),
    ("int-mixed", 32768, 24576),
    ("int-repeat", 32768, 64),
    ("bytes-unique", 16384, 16384),
    ("bytes-repeat", 16384, 128),
    ("title-unique", 4096, 4096),
    ("title-repeat", 4096, 64),
    ("record-unique", 4096, 4096),
    ("record-repeat", 4096, 64),
)


def offset(value):
    return value + 19


def section(data):
    return data.partition(b"/")[0].strip().lower()


def slug(text):
    words = "".join(c if c.isalnum() else " " for c in text.casefold()).split()
    return "-".join(words)


def title(record):
    return record[0]


def record_slug(record):
    return slug(record[0])


def fixture(label, n, distinct):
    ids = [100000 + i % distinct for i in range(n)]
    Random(SEED+n+distinct).shuffle(ids)
    signature = sha256(b"".join(i.to_bytes(4, "little") for i in ids)).hexdigest()
    if label.startswith("bytes"):
        data = [bytearray(f" A{i % 301} /Part-{i}", "ascii") for i in ids]
        return section, None, lambda: list(map(bytes, data)), signature
    if label.startswith(("title", "record")):
        series = ("Café + Lin", "Noël 42", "音楽 — Vol", "Änderung", "Shoe-kit")
        data = [f"  {series[i%5]} / No. {i}  ".encode() for i in ids]
        if label.startswith("record"):
            return record_slug, title, lambda: [[x.decode(), j] for j, x in enumerate(data)], signature
        return slug, None, lambda: [x.decode() for x in data], signature
    # Make fresh, equal integers outside the small integer cache.
    return offset, None, lambda: [i+0 for i in ids], signature


def mapping(fn, rows):
    return list(map(fn, rows))


def comprehension(fn, rows):
    return [fn(r) for r in rows]


def cached(fn, rows):
    return list(map(cache(fn), rows))


def get_memo(fn, rows, *, key=None):
    memo, out, missing = {}, [], object()
    get = memo.get
    if key is None:
        for r in rows:
            answer = get(r, missing)
            if answer is missing:
                memo[r] = answer = fn(r)
            out.append(answer)
    else:
        for r in rows:
            k = key(r)
            answer = get(k, missing)
            if answer is missing:
                memo[k] = answer = fn(r)
            out.append(answer)
    return out


def try_memo(fn, rows, *, key=None):
    memo, out = {}, []
    if key is None:
        for r in rows:
            try:
                answer = memo[r]
            except KeyError:
                memo[r] = answer = fn(r)
            out.append(answer)
    else:
        for r in rows:
            k = key(r)
            try:
                answer = memo[k]
            except KeyError:
                memo[k] = answer = fn(r)
            out.append(answer)
    return out


def grouped(fn, rows, *, key=None):
    if key is None:
        memo = dict.fromkeys(rows)
        for r in memo:
            memo[r] = fn(r)
        return list(map(memo.__getitem__, rows))
    keys = list(map(key, rows))
    memo = {}
    for k, row in zip(keys, rows):
        memo.setdefault(k, row)
    for k, row in memo.items():
        memo[k] = fn(row)
    return list(map(memo.__getitem__, keys))


def trial(method, fn, fresh, key, expected):
    rows = fresh()
    t0 = perf_counter_ns()
    c0 = process_time_ns()
    out = method(fn, rows) if key is None else method(fn, rows, key=key)
    c1 = process_time_ns()
    t1 = perf_counter_ns()
    if type(out) is not list or out != expected:
        raise AssertionError("output mismatch")
    return dict(wall=t1-t0, cpu=c1-c0)


def calls(method, fn, fresh, key, expected):
    fn_calls = key_calls = 0
    def count_fn(x):
        nonlocal fn_calls
        fn_calls += 1
        return fn(x)
    def count_key(x):
        nonlocal key_calls
        key_calls += 1
        return key(x)
    trial(method, count_fn, fresh, count_key if key else None, expected)
    return dict(fn=fn_calls, key=key_calls)


def measure(mod, label, n, distinct, cycles):
    fn, key, fresh, signature = fixture(label, n, distinct)
    expected = list(map(fn, fresh()))
    methods = dict(zip(NAMES, (mapping, comprehension, get_memo, try_memo, grouped,
                               cached, mod.direct, mod.reuse)))
    if key is not None:
        del methods["cache"]  # unhashable records
    keys = {m: key if m in ("get", "try", "group", "reuse") else None for m in methods}

    def sweep(order):
        return dict(order=order.copy(), ns={
            m: trial(methods[m], fn, fresh, keys[m], expected) for m in order
        })

    rng = Random(SEED+sum(label.encode()))
    order = list(methods)
    rng.shuffle(order)
    first = sweep(order)
    trials = []
    for _ in range(cycles):
        rng.shuffle(order)
        for _ in range(len(order)):
            trials.append(sweep(order))
            order = order[1:] + order[:1]
    medians = {name: {metric: median(r["ns"][name][metric] for r in trials)
                      for metric in ("cpu", "wall")} for name in methods}
    counts = {m: calls(methods[m], fn, fresh, keys[m], expected) for m in methods}
    for m, count in counts.items():
        if (count["fn"] != (n if m in ("map", "comp", "direct") else distinct)
                or count["key"] != (n if keys[m] else 0)):
            raise AssertionError(f"{label} {m} call count {count}")
    return dict(label=label, rows=n, distinct=distinct, id_sha256=signature,
                counts=counts, first=first, medians_ns=medians, trials=trials)


def report(record, metric):
    print(f"CPython {record['python']} on {record['machine']}, "
          f"setup {record['setup']['total_ns']/1e6:.1f} ms, median {metric} µs per batch")
    print("Case | " + " | ".join(NAMES))
    print("---" + "|---:"*len(NAMES))
    for case in record["cases"]:
        t = case["medians_ns"]
        print(" | ".join([case["label"]] +
                         [f"{t[m][metric]/1e3:.2f}" if m in t else "—" for m in NAMES]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", action="store_true", help="compile in a temporary directory")
    p.add_argument("--cycles", type=int, default=2, help="complete balanced rotations")
    p.add_argument("--json", action="store_true")
    p.add_argument("--report", type=Path, help="show saved measurements without compiling")
    p.add_argument("--metric", choices=("wall", "cpu"), default="wall")
    opts = p.parse_args()
    if opts.report:
        report(json.loads(opts.report.read_bytes()), opts.metric)
        return
    if not opts.build or opts.cycles < 1:
        p.error("pass --build to compile and choose a positive number of cycles")
    mod, setup = build()
    cases = [measure(mod, *spec, opts.cycles) for spec in CASES]
    files = ("native_batch.c", "build.py", "bench.py")
    hashes = {f: sha256(Path(__file__).with_name(f).read_bytes()).hexdigest() for f in files}
    record = dict(seed=SEED, cycles=opts.cycles, python=platform.python_version(),
                  machine=platform.machine(), system=platform.system(), gil_build=True,
                  python_compiler=platform.python_compiler(), setup=setup, sha256=hashes,
                  hashseed=os.getenv("PYTHONHASHSEED", "random"), cases=cases)
    if opts.json:
        print(json.dumps(record, sort_keys=True, allow_nan=False))
    else:
        report(record, opts.metric)


if __name__ == "__main__":
    main()
