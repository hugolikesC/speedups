"""Cold and persistent costs of one-pass thread selection on unique jobs."""
from __future__ import annotations

from time import perf_counter_ns as clock
_import = clock()
from threadmap import ThreadMap, _run, _wave
_import = clock() - _import

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import platform
import random
from statistics import median
from threading import Barrier
import zlib


def sha(block):
    return hashlib.sha256(block).digest()


def compress(block):
    return zlib.compress(block, 1)


def loop(x):
    for i in range(1152):
        x = ((x ^ i) * 1664525 + 1013904223) & 0xffffffff
    return x


def varied(block):
    if isinstance(block, int):
        return block
    return compress(block)


def blocks(count, size, rng, *, unique_body=False):
    body = rng.randbytes(size - 8)
    return [(rng.randbytes(size - 8) if unique_body else body) + i.to_bytes(8, "big")
            for i in range(count)]


def fixtures(smoke=False):
    rng = random.Random(17802)
    yield "abs_8", abs, list(range(-8, 0))
    if smoke:
        yield "python_smoke", loop, list(range(16))
        yield "sha256_smoke", sha, blocks(48, 65536, rng)
        yield "zlib_smoke", compress, blocks(48, 32768, rng, unique_body=True)
        return
    yield "abs_100k", abs, list(range(-100_000, 0))
    yield "python_loop", loop, list(range(256))
    yield "sha256_short", sha, blocks(8, 262144, rng)
    yield "sha256_256KiB", sha, blocks(160, 262144, rng)
    yield "zlib_32KiB", compress, blocks(96, 32768, rng, unique_body=True)
    yield "zlib_fast_prefix", varied, list(range(16)) + blocks(80, 32768, rng, unique_body=True)
    yield "zlib_late_switch", varied, list(range(48)) + blocks(48, 32768, rng, unique_body=True)
    yield "zlib_fast_tail", varied, blocks(16, 32768, rng, unique_body=True) + list(range(80))


def fixed(pool, fn, seq, tasks):
    if not seq:
        return []
    size = (len(seq) + tasks - 1) // tasks
    futures, out = [], []
    try:
        for i in range(0, len(seq), size):
            futures.append(pool.submit(_run, fn, seq[i:i + size]))
        for future in futures:
            out.extend(future.result())
    except BaseException:
        for future in futures:
            future.cancel()
        for future in futures:
            try:
                future.result()
            except BaseException:
                pass
        raise
    return out


def cold_fixed(fn, data, workers, factor=1):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return fixed(pool, fn, data, workers * factor)


def caller(pool, fn, data, workers):
    if not data:
        return []
    out = []
    _wave(pool, fn, data, 0, len(data), workers, out)
    return out


def cold_caller(fn, data, workers):
    with ThreadPoolExecutor(max_workers=workers - 1) as pool:
        return caller(pool, fn, data, workers)


def warmed_pool(n):
    start = clock()
    pool = ThreadPoolExecutor(max_workers=n)
    gate = Barrier(n + 1)
    jobs = [pool.submit(gate.wait) for _ in range(n)]
    gate.wait()
    for f in jobs:
        f.result()
    return pool, clock() - start


def measure(name, fn, data, workers, trials, rng):
    if len(set(data)) != len(data):
        raise AssertionError("fixture must contain only unique jobs")
    try:
        expected = [fn(x) for x in data]
    except StopIteration as exc:
        raise RuntimeError("job raised StopIteration") from exc
    pool, setup = warmed_pool(workers)
    warm = ThreadMap(fn, workers=workers, executor=pool)
    cold = None

    def fresh():
        nonlocal cold
        cold = ThreadMap(fn, workers=workers)
        return cold(data)

    methods = {
        "direct": lambda: _run(fn, data),
        "fixed_cold": lambda: cold_fixed(fn, data, workers),
        "caller_cold": lambda: cold_caller(fn, data, workers),
        "chunked_cold": lambda: cold_fixed(fn, data, workers, 4),
        "fixed_warm": lambda: fixed(pool, fn, data, workers),
        "caller_warm": lambda: caller(pool, fn, data, workers),
        "chunked_warm": lambda: fixed(pool, fn, data, 4 * workers),
        "auto_cold": fresh,
        "auto_warm": lambda: warm(data),
    }
    times = {key: [] for key in methods}
    stats = {"auto_cold": [], "auto_warm": []}
    try:
        for trial in range(trials + 1):
            order = list(methods)
            rng.shuffle(order)
            for method in order:
                answer = None
                t = clock()
                answer = methods[method]()
                elapsed = clock() - t
                if answer != expected:
                    raise AssertionError((name, method, trial))
                if trial:
                    times[method].append(elapsed)
                    if method in stats:
                        obs = (cold if method == "auto_cold" else warm).last
                        stats[method].append(obs._asdict())
    finally:
        t = clock()
        pool.shutdown(wait=True)
        teardown = clock() - t
    med = {key: median(values) for key, values in times.items()}
    ratios = {}
    for mode in ("cold", "warm"):
        controls = ["direct", "fixed_" + mode, "caller_" + mode, "chunked_" + mode]
        best = min(controls, key=med.get)
        auto = med["auto_" + mode]
        ratios[mode] = {
            "best_fixed": best,
            "best_over_auto": round(med[best] / auto, 3),
            "direct_over_auto": round(med["direct"] / auto, 3),
            "policy": dict(Counter(row["policy"] for row in stats["auto_" + mode])),
        }
    return {"name": name, "jobs": len(data), "workers": workers,
            "pool_start_ns": setup, "pool_stop_ns": teardown,
            "median_ms": {key: round(value / 1e6, 6) for key, value in med.items()},
            "ratios": ratios, "samples_ns": times, "decisions": stats}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers", type=int, default=2, choices=range(2, 9))
    p.add_argument("--trials", type=int, help="timed repetitions (7, or 1 with --smoke)")
    p.add_argument("--smoke", action="store_true", help="quick check using four small fixtures")
    args = p.parse_args()
    if args.trials is None:
        args.trials = 1 if args.smoke else 7
    if args.trials < 1:
        p.error("--trials must be positive")
    rng = random.Random(2981)
    report = {"python": platform.python_version(), "system": platform.system(),
              "architecture": platform.machine(), "workers": args.workers,
              "trials": args.trials, "smoke": args.smoke, "seed": 17802, "order_seed": 2981,
              "threadmap_import_ns": _import,
              "results": [measure(name, fn, data, args.workers, args.trials, rng)
                          for name, fn, data in fixtures(args.smoke)]}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
