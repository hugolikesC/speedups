#!/usr/bin/env python3
"""Reproducible, single-process benchmarks of lowbits, packed and orbit."""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import time

if __package__:
    from .lowbits import DigitMap
    from .orbit import HALF_TRIPLE, simulate
    from .packed import Stats, scan
else:
    from lowbits import DigitMap
    from orbit import HALF_TRIPLE, simulate
    from packed import Stats, scan

SEED = 0x2545F4914F6CDD1D9E3779B97F4A7C15


def measure(fn, batch=1):
    t = time.perf_counter_ns()
    c = time.process_time_ns()
    for _ in range(batch):
        value = fn()
    cpu = time.process_time_ns() - c
    wall = time.perf_counter_ns() - t
    return value, cpu // batch, wall // batch


def run_case(name, steps, methods, repeats):
    """Calibrate once, then rotate method order. Equality checks are untimed."""
    samples = {}
    names = list(methods)
    for i, method in enumerate(names):
        value, cpu, _ = measure(methods[method])
        if i == 0:
            expected = value
        elif value != expected:
            raise AssertionError((name, method, "calibration mismatch"))
        batch = max(1, min(256, 5_000_000 // max(1, cpu)))
        samples[method] = dict(batch=batch, cpu_ns=[], wall_ns=[])
    for r in range(repeats):
        split = r % len(names)
        for method in names[split:] + names[:split]:
            entry = samples[method]
            value, cpu, wall = measure(methods[method], entry["batch"])
            if value != expected:
                raise AssertionError((name, method, "timed result mismatch"))
            entry["cpu_ns"].append(cpu)
            entry["wall_ns"].append(wall)
    for label in ("cpu", "wall"):
        for entry in samples.values():
            entry[label + "_median_ns"] = int(statistics.median(entry[label + "_ns"]))
        base = samples[names[0]][label + "_median_ns"]
        for entry in samples.values():
            entry[label + "_speedup"] = round(base / max(1, entry[label + "_median_ns"]), 3)
    return dict(name=name, steps=steps, reference=names[0], results=samples)


def direct_endpoint(seed, n):
    x = seed
    for _ in range(n):
        x += x >> 1
    return x


def direct_affine(seed, n):
    x = seed
    for _ in range(n):
        x = (5 * x + 3) >> 2
    return x


def direct_tails(seed, n):
    x = seed
    tails = (3, 1, 5, 2)
    for _ in range(n):
        x = 7 * (x >> 2) + tails[x & 3]
    return x


def direct_scan(data):
    score = lo = hi = lo_at = hi_at = ones = runs = length = 0
    previous = None
    for byte in data:
        for _ in range(8):
            bit = byte & 1
            byte >>= 1
            ones += bit
            runs += previous != bit
            previous = bit
            length += 1
            score += 5 if bit else -3
            if score < lo:
                lo, lo_at = score, length
            if score > hi:
                hi, hi_at = score, length
    return Stats(length, ones, runs, data[0] & 1 if data else None,
                 previous, lo, lo_at, hi, hi_at, -3, 5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="short smoke benchmark")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    small, medium, large = (1024, 8192, 16384) if args.quick else (4096, 65536, 131072)
    out = dict(python=platform.python_implementation(),
               version=platform.python_version(), machine=platform.machine(),
               repeats=args.repeats, quick=args.quick,
               seed_hex=hex(SEED), table_setup={}, cases=[])
    affine = DigitMap.affine(5, 2, 3)
    nonlinear = DigitMap(2, 7, (3, 1, 5, 2))
    for label, rule in [("half_triple", HALF_TRIPLE), ("affine", affine), ("tails", nonlinear)]:
        for width in (8, 16):
            _, cpu, wall = measure(lambda: rule.warmup(width))
            out["table_setup"][f"{label}.{width}"] = dict(cpu_ns=cpu, wall_ns=wall)

    def add(name, steps, methods):
        out["cases"].append(run_case(name, steps, methods, args.repeats))

    def endpoints(name, n, rule, literal):
        add(name, n, {
            "literal": lambda: literal(SEED, n),
            "jump8": lambda: rule.advance(SEED, n),
            "jump16": lambda: rule.advance(SEED, n, width=16),
        })

    endpoints("affine_offset", large, affine, direct_affine)
    endpoints("arbitrary_tails", medium, nonlinear, direct_tails)
    endpoints("half_triple_endpoint", large, HALF_TRIPLE, direct_endpoint)

    data = bytes((73 * i + 19) & 255 for i in range(large // 8))
    scan(data[:1], zero=-3, one=5)
    add("weighted_bits", len(data) * 8, {
        "literal": lambda: direct_scan(data),
        "byte_scan": lambda: scan(data, zero=-3, one=5),
    })

    def trace(name, x, n):
        add(name, n, {
            "literal": lambda: simulate(x, n, engine="literal"),
            "runs": lambda: simulate(x, n, engine="runs"),
            "jump8": lambda: simulate(x, n),
            "jump16": lambda: simulate(x, n, width=16),
        })

    for n in (small, medium, large):
        trace("mixed_trace", SEED, n)
    # A deliberately structured number. The first half is even. Choose an
    # odd cofactor so the midpoint is 1 modulo 2**(medium//2).
    half = medium // 2
    two_runs = pow(3, -half, 1 << half) << half
    example = simulate(two_runs, medium, engine="runs")
    if (example.runs, example.even, example.odd) != (2, half, half):
        raise AssertionError("invalid two-run sample")
    trace("two_run_trace", two_runs, medium)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
