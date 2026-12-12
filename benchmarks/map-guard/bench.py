"""Compare bounded and trusted guards against public AdaptiveMap and fixed controls."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from math import isqrt
from pathlib import Path
import platform
from random import Random
from runpy import run_path
from statistics import median
from time import perf_counter_ns

from guarded import GuardedMap
from public_workloads import fixtures


def full(fn, data):
    op = cache(fn)
    try:
        return list(map(op, data))
    finally:
        op.cache_clear()


def group(fn, data):
    d = dict.fromkeys(data)
    for k in d:
        d[k] = fn(k)
    return [d[k] for k in data]


def measure(name, fn, data, cls, trials, rng, native):
    expected = [fn(x) for x in data]
    n, d = len(data), len(set(data))
    methods = {
        "direct": lambda: list(map(fn, data)),
        "grouped": lambda: group(fn, data),
        "full": lambda: full(fn, data),
    }
    samplers = {"guard": Random(8223), "trusted": Random(8223)}
    policies = {"guard": GuardedMap, "trusted": GuardedMap}
    if native is not None:
        policies["native_guard"] = native
        samplers["native_guard"] = Random(8223)
    names = list(methods) + ["public"] + list(policies)
    times = {k: [] for k in names}
    stats = {k: [] for k in ["public"] + list(policies)}
    for trial in range(trials + 1):
        rng.shuffle(names)
        for label in names:
            answer, op = None, None
            t = perf_counter_ns()
            if label in methods:
                answer = methods[label]()
            else:
                op = (cls(fn) if label == "public" else
                      policies[label](fn, strict=label != "trusted", rng=samplers[label]))
                answer = op(data)
            elapsed = perf_counter_ns() - t
            if answer != expected:
                raise AssertionError((name, trial, label))
            if op is not None and not d <= op.last.evaluations <= n:
                raise AssertionError((name, trial, label, op.last))
            if trial:
                times[label].append(elapsed)
                if op is not None:
                    stats[label].append(op.last._asdict())
    med = {k: median(row) for k, row in times.items()}
    return {"case": name, "n": n, "distinct": d,
            "median_ms": {k: round(v / 1e6, 6) for k, v in med.items()},
            **{"public_over_"+k: round(med["public"]/med[k], 3) for k in policies},
            "routes": {k: dict(Counter(x["strategy"] for x in v)) for k,v in stats.items()},
            "samples_ns": times, "stats": stats}


def extra():
    rng = Random(8182)
    numbers = [rng.getrandbits(8192) for _ in range(48)]
    copies = [int.from_bytes(numbers[i % 48].to_bytes(1024, "big"), "big")
              for i in range(1152)]
    yield "equal_large_copies", isqrt, copies
    records = [(i % 48, "a" if i % 2 else "b") for i in range(1152)]
    yield "tuple_records", lambda k: isqrt((k[0] + 1) << 4096), records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    parser.add_argument("source", type=Path, nargs="?",
                        default=here.parent.parent / "speedups" / "adaptive.py",
                        help="public policy (default ../../speedups/adaptive.py)")
    parser.add_argument("limits", type=Path, nargs="?",
                        default=here.parent / "map-limits" / "limits.py",
                        help="counterexamples (default ../map-limits/limits.py)")
    parser.add_argument("--trials", type=int, default=7)
    parser.add_argument("--native", action="store_true", help="also compile the CPython preflight")
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("need at least one trial")
    cls = run_path(str(args.source))["AdaptiveMap"]
    cases = run_path(str(args.limits))["cases"]
    rng = Random(8841)
    result = {"python": platform.python_version(), "system": platform.system(),
              "machine": platform.machine(), "trials": args.trials,
              "source_sha256": sha256(args.source.read_bytes()).hexdigest(),
              "order_seed": 8841, "probe_seed": 8223, "data_seed": 33018}
    native = None
    if args.native:
        start = perf_counter_ns()
        from native_guard import build_type
        native = build_type()
        result["native_setup_ms"] = (perf_counter_ns() - start) / 1e6
    for key, producer in (("public", fixtures), ("limits", cases), ("extra", extra)):
        result[key] = [measure(name, fn, data, cls, args.trials, rng, native)
                       for name, fn, data in producer()]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
