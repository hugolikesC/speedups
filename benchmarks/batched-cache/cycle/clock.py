"""Producer-side grouping under a known request limit, including planning and assembly."""
from __future__ import annotations

import argparse
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent / "Q"), str(ROOT / "benchmarks"),
                str(ROOT / "benchmarks/changes"), str(ROOT)]
from balance import blocked_orders, check_balance
from boundaries import plan
from speedups import batched
from tables import require, unique, nonfinite, VERSIONS

N = 4112
K = 16
LIMIT = 64
SEED = 977731
COUNTS = (16, 17, 33, N)
PRICES = ("table", "json")
require(Path(batched.__file__).resolve() == ROOT / "speedups/batched.py", "wrong module")


def direct(fn, keys):
    return list(map(fn, keys))


def lru16(fn, keys):
    return list(map(lru_cache(K)(fn), keys))


def lru17(fn, keys):
    return list(map(lru_cache(K+1)(fn), keys))


def unbounded(fn, keys):
    return list(map(lru_cache(None)(fn), keys))


def collect(fn, groups):
    out = []
    for row in batched.map_batches(fn, groups, K):
        out.extend(row)
    return out


def fixed(fn, keys):
    return collect(fn, (keys[i:i+LIMIT] for i in range(0, len(keys), LIMIT)))


def short_first(fn, keys):
    def chunks():
        first = (len(keys)-1) % LIMIT + 1
        yield keys[:first]
        for i in range(first, len(keys), LIMIT):
            yield keys[i:i+LIMIT]
    return collect(fn, chunks())


def optimal(fn, keys):
    def chunks():
        ends = plan(([key] for key in keys), K, LIMIT).ends
        start = 0
        for stop in ends:
            yield keys[start:stop]
            start = stop
    return collect(fn, chunks())


METHODS = {fn.__name__: fn for fn in
           (direct, lru16, lru17, unbounded, fixed, short_first, optimal)}


def pins():
    files = ["benchmarks/batched-cache/cycle/clock.py", "benchmarks/batched-cache/Q/boundaries.py",
             "benchmarks/changes/tables.py", "benchmarks/balance.py", "speedups/__init__.py",
             "speedups/batched.py"]
    return {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in files}


def checksum(data):
    raw = {k: v for k, v in data.items() if k != "sha256"}
    return sha256(json.dumps(raw, allow_nan=False, sort_keys=True,
                             separators=(",", ":")).encode()).hexdigest()


def fixture(d, price):
    # The 17-ID case is the sharp example. Controls change only the ID count.
    keys = [str(i % d) for i in range(N)]
    totals = {}
    catalog = {}
    for i in range(d):
        records = [(i*31 + 17*j) % 101 for j in range(24)]
        totals[str(i)] = sum(records)
        if price == "json":
            catalog[str(i)] = json.dumps([{"amount": v} for v in records],
                                         separators=(",", ":"))

    def calculate(key):
        return sum(item["amount"] for item in json.loads(catalog[key]))

    fn = totals.__getitem__ if price == "table" else calculate
    return keys, fn, [totals[q] for q in keys]


def check_counts(keys):
    # Direct set differences at each boundary. No cache implementation.
    def grouped(first):
        current = ()
        start, stop, calls = 0, first, 0
        while start < len(keys):
            batch = keys[start:stop]
            calls += len(set(batch).difference(current))
            current = tuple(dict.fromkeys([*reversed(batch), *current]))[:K]
            start, stop = stop, stop + LIMIT
        return calls

    d = len(set(keys))
    aligned = grouped((len(keys)-1) % LIMIT + 1)
    # A cycle incurs all misses under LRU whenever D exceeds capacity.
    best = plan(([key] for key in keys), K, LIMIT)
    require(best.calls <= min(grouped(LIMIT), aligned) and best.distinct == d, "bounds")
    if d == 17:
        require(best.calls == aligned == 80 and best.split_calls == N, "sharp case")
    return dict(direct=N, lru16=N if d > K else d, lru17=N if d > K+1 else d, unbounded=d,
                fixed=grouped(LIMIT), short_first=aligned, optimal=best.calls)


def one(d, price, rng):
    keys, fn, truth = fixture(d, price)
    saved = keys.copy()
    calls = {}

    def counted(q):
        calls[key] += 1
        return fn(q)

    for key, method in METHODS.items():
        calls[key] = 0
        require(method(counted, keys) == truth and keys == saved, "counted call")
    require(calls == check_counts(keys), "call counts")
    rounds = []
    for timed, order in blocked_orders(METHODS, rng):
        ns = {}
        for key in order:
            method = METHODS[key]
            start = perf_counter_ns()
            result = method(fn, keys)
            ns[key] = perf_counter_ns()-start
            require(result == truth and all(type(x) is int for x in result)
                    and type(result) is list and keys == saved, "wrong results")
            del result
        if timed:
            rounds.append(dict(order=order, ns=ns))
    return dict(ids=d, price=price, calls=calls, rounds=rounds)


def verify(data):
    require(data["sources"] == pins() and data["sha256"] == checksum(data), "digest")
    require(data["methods"] == list(METHODS) and data["seed"] == SEED
            and data["hash_seed"] == "280173", "metadata")
    require(data["python"] in VERSIONS.values() and data["implementation"] == "CPython",
            "runtime")
    rng = Random(SEED)
    tests = [(d, price) for price in PRICES for d in COUNTS]
    expected = {d: check_counts([str(i % d) for i in range(N)]) for d in COUNTS}
    for record, (d, price) in zip(data["cases"], tests, strict=True):
        require((record["ids"], record["price"]) == (d, price), "case")
        require(record["calls"] == expected[d], "wrong work")
        orders = [trial["order"] for trial in record["rounds"]]
        require(orders == [order for timed, order in blocked_orders(METHODS, rng) if timed], "order")
        check_balance(orders, METHODS)
        for row in record["rounds"]:
            require(set(row["ns"]) == set(METHODS)
                    and all(type(ns) is int and ns > 0 for ns in row["ns"].values()), "clock")


def load(path):
    data = json.loads(path.read_bytes(), object_pairs_hook=unique, parse_constant=nonfinite)
    verify(data)
    return data


def measure():
    require(os.environ.get("PYTHONHASHSEED") == "280173" and not sys.flags.ignore_environment,
            "set PYTHONHASHSEED=280173")
    rng = Random(SEED)
    cases = [one(d, price, rng) for price in PRICES for d in COUNTS]
    data = dict(seed=SEED, hash_seed="280173", python=platform.python_version(),
                implementation=platform.python_implementation(), machine=platform.machine(),
                os=platform.system(), sources=pins(), methods=list(METHODS), cases=cases)
    data["sha256"] = checksum(data)
    verify(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.verify:
        load(args.verify)
        print("Checked all eight cases.")
    else:
        print(json.dumps(measure(), allow_nan=False, separators=(",", ":")))
