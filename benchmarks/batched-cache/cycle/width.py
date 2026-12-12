"""Change only grouping in the package. Compare paid slicing and a larger LRU."""
from pathlib import Path
import argparse
import json
import os
import platform
from random import Random

import clock as c
import tables as t

HERE = Path(__file__).resolve().parent
WIDTHS = (1, 8, 16, 32, 64, 128, 512, c.N)
SEED = 753012


def grouped(size):
    def serve(fn, keys):
        def batches():
            first = (len(keys)-1) % size + 1
            yield keys[:first]
            for i in range(first, len(keys), size):
                yield keys[i:i+size]
        return c.collect(fn, batches())
    return serve


METHODS = {f"k{k}": grouped(k) for k in WIDTHS}
METHODS.update(direct=c.direct, lru16=c.lru16, lru17=c.lru17)


def pins():
    return {**c.pins(), "benchmarks/batched-cache/cycle/width.py":
            c.sha256(Path(__file__).read_bytes()).hexdigest()}


def expected(width):
    # In the 17-ID cycle, the first min(17, size) positions all need
    # calls when starting cold. Subsequent groups shorter than 17 also
    # miss exactly once if the incoming cache already contains 16 IDs.
    cache = set()
    count = peak = 0
    for stop in range((c.N-1) % width+1, c.N+1, width):
        start = max(0, stop-width)
        ids = {i % 17 for i in range(start, stop)}
        count += len(ids-cache)
        peak = max(peak, len(ids | cache))
        cache = {i % 17 for i in range(max(0, stop-16), stop)}
    return count, peak


def verify(run):
    t.require(run["sha256"] == c.checksum(run) and run["sources"] == pins(), "digest")
    t.require(run["methods"] == list(METHODS) and run["seed"] == SEED
              and run["hash_seed"] == "280173", "protocol")
    rng = Random(SEED)
    wanted = {f"k{k}": expected(k)[0] for k in WIDTHS}
    wanted.update(direct=c.N, lru16=c.N, lru17=17)
    for price, case in zip(c.PRICES, run["cases"], strict=True):
        t.require(case["price"] == price and case["calls"] == wanted, "calls")
        orders = [trial["order"] for trial in case["rounds"]]
        t.require(orders == [o for timed, o in c.blocked_orders(METHODS, rng) if timed], "schedule")
        c.check_balance(orders, METHODS)
        for row in case["rounds"]:
            t.require(set(row["ns"]) == set(METHODS)
                      and all(type(v) is int and v > 0 for v in row["ns"].values()), "time")


def measure():
    t.require(os.environ.get("PYTHONHASHSEED") == "280173" and not c.sys.flags.ignore_environment,
              "set PYTHONHASHSEED=280173")
    rng = Random(SEED)
    cases = []
    for price in c.PRICES:
        keys, fn, truth = c.fixture(17, price)
        copy = keys.copy()
        calls, rounds = {}, []

        def counted(q):
            calls[method] += 1
            return fn(q)

        for method, run in METHODS.items():
            calls[method] = 0
            t.require(run(counted, keys) == truth, "counted result")
        for timed, order in c.blocked_orders(METHODS, rng):
            ns = {}
            for method in order:
                run = METHODS[method]
                start = c.perf_counter_ns()
                result = run(fn, keys)
                ns[method] = c.perf_counter_ns()-start
                t.require(type(result) is list and result == truth and keys == copy
                          and all(type(v) is int for v in result), "wrong result")
                del result
            if timed:
                rounds.append(dict(order=order, ns=ns))
        cases.append(dict(price=price, calls=calls, rounds=rounds))
    data = dict(seed=SEED, hash_seed="280173", python=platform.python_version(),
                implementation=platform.python_implementation(), machine=platform.machine(),
                os=platform.system(), methods=list(METHODS), sources=pins(), cases=cases)
    data["sha256"] = c.checksum(data)
    verify(data)
    print(json.dumps(data, allow_nan=False, separators=(",", ":")))


def report():
    print("""# Same mapper across eight group sizes

The [4,112 requests](README.md) cycle through 17 IDs. All grouped runs
use the identical packaged mapper, with a 16-entry cache **between**
groups. The first group takes the remainder, or a whole group if the
division is exact. Producing slices and combining results are timed.
Each caller asks for one flat output list. Larger groups can postpone
delivery and use more temporary space.

Times are median milliseconds over 22 balanced calls. Peak IDs counts
distinct reusable answers during service, excluding the output list.
This is a count, separate from the [byte study](../O/README.md).
Direct and both LRUs receive the same flat IDs and have no slicing cost.
""")
    t.table("Python", "Task", "Method", "Width", "Peak IDs", "Calls", "ms",
            "Singleton ratio", "LRU16 ratio", "LRU17 ratio")
    for tag, version in t.VERSIONS.items():
        data = json.loads((HERE / f"width-{tag}.json").read_bytes(),
                          object_pairs_hook=t.unique, parse_constant=t.nonfinite)
        verify(data)
        t.require(data["python"] == version and data["implementation"] == "CPython", "runtime")
        for case in data["cases"]:
            times = {k: t.median2(case, k) for k in METHODS}
            for k, value in times.items():
                width = int(k[1:]) if k.startswith("k") else 0
                peak = expected(width)[1] if width else {"lru16": 16, "lru17": 17, "direct": 0}[k]
                t.row(version, case["price"], "package" if width else k, width or "–",
                      peak, case["calls"][k], t.ms(value),
                      *(f"{times[q]/value:.3f}" for q in ("k1", "lru16", "lru17")))
    print()
    print("Raw trials for " + ", ".join(f"[{version}](width-{tag}.json)"
          for tag, version in t.VERSIONS.items()) + ".")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true")
    if parser.parse_args().measure:
        measure()
    else:
        report()
