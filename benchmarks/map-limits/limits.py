"""Small adversarial checks for the public, stratified AdaptiveMap."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from math import copysign, isqrt
from pathlib import Path
import platform
import random
import runpy
from statistics import median
from struct import pack
import sys
from time import perf_counter_ns


def sampled(n):
    """The tail positions inspected if the cost gate opens, zero-based."""
    if n <= 576:
        return set(range(64, n))
    ends = [64 + i * (n - 64) // 8 for i in range(1, 9)]
    return {j for end in ends for j in range(end - 64, end)}


def bounded_root(x):
    return isqrt(x) if x.bit_length() <= 4096 else None


def exponent_root(bits):
    return isqrt((1 << bits) - 1)


def cases():
    n = 4160
    probe = sampled(n)
    small = 1 << 1023
    # Separate the integer roots, too, so shifted output would be detected.
    hidden = [small + (i << 540) if i < 64 or i in probe else small for i in range(n)]
    yield "hidden_repeats", isqrt, hidden
    shuffled = hidden[64:]
    random.Random(402).shuffle(shuffled)
    yield "same_tail_shuffled", isqrt, hidden[:64] + shuffled

    giant = 1 << 32767
    data = [small + (i << 540) if i < 64 else small if i in probe else giant + i
            for i in range(n)]
    yield "reverse_skew", bounded_root, data
    yield "wide_hash", int.bit_length, [(1 << 262143) + i for i in range(64)]

    # Exactly one hole in the stratified sample, despite 512 checked positions.
    assert set(range(64, 577)) - sampled(577) == {512}
    exponents = list(range(20000, 20064)) + list(range(1, 514))
    exponents[512] = exponents[513] = 524288
    yield "one_gap", exponent_root, exponents
    visible = exponents.copy()
    visible[511], visible[512] = visible[512], visible[511]
    yield "same_tail_swapped", exponent_root, visible


def counts(data):
    """Exact combinatorial counts, independent of wall-clock decisions."""
    n = len(data)
    head = set(data[:64])
    probe = sampled(n)
    observed = head.union(data[i] for i in probe)
    hits = len(probe) - (len(observed) - len(head))
    distinct = len(set(data))
    return {"n": n, "distinct": distinct, "probe": len(probe),
            "probe_hits": hits, "direct_calls": len(head) + max(0, n - 64),
            "reuse_calls": distinct}


def checked_count(op, info):
    stats = op.last
    expected = info["direct_calls" if stats.strategy == "direct" else "reuse_calls"]
    if stats.evaluations != expected or stats.inputs != info["n"]:
        raise AssertionError((stats, info))
    if info["n"] > 64 and not info["probe_hits"] and stats.strategy != "direct":
        raise AssertionError(("zero hits should force direct", stats))


def trace(cls, fn, data, info, expected):
    # Instrument only a separate correctness pass. These hooks are absent
    # from timings. The two wide-key cases use plain ints in all timed runs.
    class Meter(int):
        hashes = limbs = 0

        def __hash__(self):
            Meter.hashes += 1
            width = sys.int_info.bits_per_digit
            Meter.limbs += (self.bit_length() + width - 1) // width
            return int.__hash__(self)

    marked = [Meter(x) if x.bit_length() > 4096 else x for x in data]
    calls = 0

    def observed(x):
        nonlocal calls
        calls += 1
        return fn(x)

    op = cls(observed)
    actual = op(marked)
    checked_count(op, info)
    if actual != expected or calls != op.last.evaluations:
        raise AssertionError(("instrumentation mismatch", calls, op.last))
    return {"route": op.last.strategy, "calls": calls,
            "wide_hash_calls": Meter.hashes, "wide_integer_digits": Meter.limbs}


def measure(cls, fn, data, trials, info, expected):
    def always():
        cached = cache(fn)
        try:
            return list(map(cached, data))
        finally:
            cached.cache_clear()

    op = cls(fn)
    methods = {"direct": lambda: list(map(fn, data)), "cache": always,
               "adaptive": lambda: op(data)}
    times = {k: [] for k in methods}
    decisions = Counter()
    rng = random.Random(318)
    for trial in range(trials + 1):
        order = list(methods)
        rng.shuffle(order)
        for name in order:
            result = None
            start = perf_counter_ns()
            result = methods[name]()
            duration = perf_counter_ns() - start
            if result != expected:
                raise AssertionError(("incorrect value", name))
            if name == "adaptive":
                checked_count(op, info)
                if trial:
                    decisions[op.last.strategy] += 1
            if trial:
                times[name].append(duration)
    ms = {k: round(median(v) / 1e6, 6) for k, v in times.items()}
    return {"decisions": dict(decisions), "median_ms": ms, "samples_ns": times}


def exception_kind(invoke):
    try:
        invoke()
    except Exception as exc:
        return type(exc).__name__
    return "returned"


def exceptions(cls):
    tested = 0
    for n in (1, 2, 64, 65, 577):
        for custom in (False, True):
            for bad in sorted({0, n // 2, n - 1}):
                for error in (KeyError, ZeroDivisionError, ValueError):
                    def fails(x):
                        if x == bad:
                            raise error(x)
                        return x + 1
                    op = cls(fails, key=(lambda x: x) if custom else None)
                    try:
                        op(range(n))
                    except error as exc:
                        if exc.args != (bad,):
                            raise AssertionError(exc.args)
                    else:
                        raise AssertionError(("lost exception", n, bad, error))
                    tested += 1

    def first(row):
        return next(iter(row))

    op = cls(first)
    try:
        outer = list(map(op, [[(1,)], [()], [(2,)]]))
    except Exception as exc:
        outer = type(exc).__name__
    # A manual key loop can expose the same distinction when reuse is chosen.
    heavy = list(range(20000, 20064)) + [20000] * 64 + [0]

    def stop(x):
        return exponent_root(x) if x else next(iter(()))

    for error in (KeyError, ZeroDivisionError, ValueError):
        def late(x):
            if not x:
                raise error(x)
            return exponent_root(x)
        for key in (None, lambda x: x):
            if exception_kind(lambda: cls(late, key=key)(heavy)) != error.__name__:
                raise AssertionError(("lost late exception", error))
            tested += 1

    return {"ordinary_cases": tested,
            "singleton": exception_kind(lambda: op([()])),
            "outer_map_of_batches": outer,
            "two_items": exception_kind(lambda: op([(1,), ()])),
            "stream": exception_kind(lambda: list(op.stream([()]))),
            "explicit_key_head": exception_kind(lambda: cls(len, key=first)([(1,), ()])),
            "reuse_default": exception_kind(lambda: cls(stop)(heavy)),
            "reuse_explicit_key": exception_kind(lambda: cls(stop, key=lambda x: x)(heavy))}


def outside_contract(cls):
    # These callbacks are deterministic, but default/coarse keys merge
    # inputs whose outcomes differ. More precise keys restore the contract.
    values = [-0.0, 0.0]
    sign = lambda x: copysign(1.0, x)
    rows = ["A,1", "A,bad"]
    parse = lambda row: int(row.partition(",")[2])
    group = lambda row: row.partition(",")[0]
    return {
        "signed_zero_direct": [sign(x) for x in values],
        "signed_zero_default": cls(sign)(values),
        "signed_zero_bit_key": cls(sign, key=lambda x: pack(">d", x))(values),
        "parse_full_key": exception_kind(lambda: cls(parse)(rows)),
        "parse_coarse_key": cls(parse, key=group)(rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="path to the public speedups/adaptive.py")
    parser.add_argument("--trials", type=int, default=5, help="0 for counts and checks only")
    args = parser.parse_args()
    if args.trials < 0:
        parser.error("trials must be nonnegative")
    cls = runpy.run_path(str(args.source))["AdaptiveMap"]
    result = {"python": platform.python_version(), "system": platform.system(),
              "machine": platform.machine(), "trials": args.trials,
              "source_sha256": sha256(args.source.read_bytes()).hexdigest(),
              "cases": {}}
    # Derive every deterministic count before recording any benchmark.
    for name, fn, data in cases():
        result["cases"][name] = {"counts": counts(data)}
    result["exceptions"] = exceptions(cls)
    result["outside_contract"] = outside_contract(cls)
    for name, fn, data in cases():
        expected = [fn(x) for x in data]
        row = result["cases"][name]
        info = row["counts"]
        row["untimed_trace"] = trace(cls, fn, data, info, expected)
        # Distinct payloads at each position with one canonical integer key.
        custom = cls(lambda pair: fn(pair[1]), key=lambda pair: pair[1])
        if custom(enumerate(data)) != expected:
            raise AssertionError(("incorrect custom-key result", name))
        checked_count(custom, info)
        row["custom_key_route"] = custom.last.strategy
        if args.trials:
            row.update(measure(cls, fn, data, args.trials, info, expected))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
