"""Recheck one implementation change at a time against the pinned v0.3 source."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import speedups
from intervals import workload
from ranges import inputs

REVISION = "e7dd54373c064dab8bb6f0b7bb8fb467cc8fe484"
SOURCES = {
    "__init__": "3dd31ae84021942fc65a9a3f998ff6a38dd9bd9108dd45f793457110ebabbadc",
    "flight": "607fe6583b44412efaf83ef342de98f51f620fc7fb46317b7ea12c97175410b9",
    "ranges": "41619cdc8a7bfe9dcfcb199d279adcab9702d31670ca6ef24658ecd9fbf36bec",
    "intervals": "0d6031f28523456e454911b5c5e2fdeb5eefc97b298a5cae389b2a26d1838da3",
}


def baseline(folder):
    """Read only pinned, hash-checked package files from local Git history."""
    for name, expected in SOURCES.items():
        p = f"speedups/{name}.py"
        data = subprocess.check_output(["git", "cat-file", "blob", f"{REVISION}:{p}"], cwd=ROOT)
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"unexpected content for {p}")
        (folder / (name + ".py")).write_bytes(data)
    spec = importlib.util.spec_from_file_location("speedups_v03", folder / "__init__.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def row(label, times, **extras):
    medians = {name: statistics.median(a) for name, a in times.items()}
    pairs = [x / y for x, y in zip(times["previous"], times["current"])]
    return {"name": label,
            "median_ms": {k: round(t / 1e6, 6) for k, t in medians.items()},
            "ratio_of_medians": round(medians["previous"] / medians["current"], 3),
            "median_of_ratios": round(statistics.median(pairs), 3),
            "faster_pairs": sum(v > 1 for v in pairs),
            **extras, "samples_ns": times}


def compare(name, methods, trials, rng, inner=1):
    times = {k: [] for k in methods}
    order = list(methods)
    expected = methods["previous"]()
    for run in range(trials + 1):
        rng.shuffle(order)
        for key in order:
            f = methods[key]
            start = time.perf_counter_ns()
            for _ in range(inner):
                result = f()
            elapsed = time.perf_counter_ns() - start
            if result != expected:
                raise AssertionError((name, key, run))
            if run:
                times[key].append(elapsed / inner)
    return row(name, times, inner=inner)


async def batch_case(modules, trials, rng, size, *, warm, generated):
    # Use ordinary values as the result so neither version keeps key objects alive.
    unique = min(512, size)
    values = [i % unique for i in range(size)]
    rng.shuffle(values)
    prefix = "p" * 128
    sources = [prefix + str(k) if generated else k for k in range(unique)]
    expected = [k * 3 for k in values]

    async def read(k):
        return int(k[128:] if generated else k) * 3

    async def once(cls, memory=False):
        async with cls(read, concurrency=16, max_entries=unique, ttl=3600 if warm else 0) as pool:
            if warm:
                await pool.get_many(sources)
            if memory:
                tracemalloc.start()
            start = time.perf_counter_ns()
            keys = (prefix + str(x) for x in values) if generated else values
            result = await pool.get_many(keys)
            elapsed = time.perf_counter_ns() - start
            if memory:
                peak = tracemalloc.get_traced_memory()[1]
                tracemalloc.stop()
            if result != expected or pool.stats.started != unique:
                raise AssertionError((warm, generated, pool.stats))
        return peak if memory else elapsed

    order = list(modules)
    times = {name: [] for name in order}
    for run in range(trials + 1):
        rng.shuffle(order)
        for name in order:
            t = await once(modules[name].SingleFlight)
            if run:
                times[name].append(t)
    peaks = {name: await once(module.SingleFlight, memory=True) for name, module in modules.items()}
    label = f"batch_{'generator' if generated else 'list'}_{'warm' if warm else 'cold'}"
    return row(label, times, size=size, distinct=unique, peak_traced_bytes=peaks)


def array_cases(modules, trials, rng):
    import numpy as np

    data, queries = inputs(32768, 256, "wide", random.Random(1388))
    q = np.asarray(queries, dtype=np.int64)
    values = np.asarray(data, dtype=np.int64)
    built = {k: mod.RangeIndex.from_numpy(values) for k, mod in modules.items()}
    for count in (1, 16, 256):
        sub = q[:count]
        yield compare(f"array_warm_{count}", {
            name: (lambda tree=tree: tree.kth_numpy(sub)) for name, tree in built.items()
        }, trials, rng, 12 if count < 32 else 4)
    for label, raw in (("mixed", data), ("ordered", sorted(data))):
        yield compare(f"array_total_{label}", {
            name: (lambda cls=module.RangeIndex: cls.from_numpy(
                np.array(raw, dtype=np.int64)).kth_numpy(np.array(queries, dtype=np.int64)))
            for name, module in modules.items()
        }, trials, rng)


def interval_cases(modules, trials, rng):
    for shape in ("wide", "short", "repeated"):
        rows, windows = workload(8192, 256, "wide" if shape == "repeated" else shape)
        if shape == "repeated":
            rows = rows[:64] * 128
        indexes = {k: m.IntervalIndex(rows) for k, m in modules.items()}

        def run(idx):
            return [idx.query(a, b) for a, b in windows]

        yield compare("interval_warm_" + shape, {
            name: (lambda idx=idx: run(idx)) for name, idx in indexes.items()
        }, trials, rng, 4)
        yield compare("interval_total_" + shape, {
            name: (lambda cls=mod.IntervalIndex: run(cls(rows))) for name, mod in modules.items()
        }, trials, rng)


async def run(options, old):
    modules = {"previous": old, "current": speedups}
    samples = []
    rng = random.Random(2471)
    report = {"baseline": REVISION, "python": platform.python_version(),
              "platform": platform.system(), "architecture": platform.machine(),
              "seed": 2471, "trials": options.trials, "samples": samples}
    if "batch" in options.suites:
        for generated in (False, True):
            for warm in (False, True):
                samples.append(await batch_case(modules, options.trials, rng, options.size,
                                                warm=warm, generated=generated))
    if "array" in options.suites:
        import numpy as np

        report["numpy"] = np.__version__
        samples.extend(array_cases(modules, options.trials, rng))
    if "interval" in options.suites:
        samples.extend(interval_cases(modules, options.trials, rng))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=100000)
    parser.add_argument("--trials", type=int, default=9)
    parser.add_argument("--suites", nargs="+", choices=("batch", "array", "interval"),
                        default=["batch", "interval"], help="array requires NumPy 2+")
    opts = parser.parse_args()
    if min(opts.size, opts.trials) < 1:
        parser.error("positive size and trials required")
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(run(opts, baseline(Path(folder))))
