"""Benchmark end-to-end and reusable exact range selection on identical workloads."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import platform
import random
import statistics
import subprocess
import time
from array import array
from pathlib import Path
from tempfile import TemporaryDirectory

from native import Backend, _snapshot, build, compiler


def inputs(n, count, shape):
    rng = random.Random(1388)
    if shape == "signed":
        data = [rng.randrange(-(1 << 63), 1 << 63) for _ in range(n)]
        data[:2] = [-(1 << 63), (1 << 63) - 1]
    else:
        data = [rng.randrange(256) if rng.random() < .95 else rng.randrange(256, 2048)
                for _ in range(n)]
    windows = []
    for q in range(count):
        length = rng.randint(8, 32) if shape == "short" else rng.randint(n // 4, 3 * n // 4)
        i = rng.randint(0, n - length)
        percentile = (50, 90, 99)[q % 3]
        k = (percentile * length + 99) // 100 - 1
        windows.append((i, i + length, k))
    return data, windows


def case(backend, direct, data, windows, shape, trials, np, reference_index):
    """Times include argument validation, answer materialization, and Python calls."""
    tree = backend.index(data)
    typed = array("q", data)
    flat = array("q", itertools.chain.from_iterable(windows))
    rows = memoryview(flat).cast("B").cast("q", shape=(len(windows), 3))
    allow_histogram = shape != "signed"

    def sorted_slices():
        return [sorted(data[i:j])[k] for i, j, k in windows]

    expected = sorted_slices()
    methods = {
        "sort_total": sorted_slices,
        "native_sample_pack": lambda: _snapshot(data),
        "native_query_pack": lambda: _snapshot(windows, rows=True),
        "native_build": lambda: backend.index(data),
        "native_reuse": lambda: tree.kth_many(windows),
        "native_total": lambda: backend.index(data).kth_many(windows),
        "native_buffer_build": lambda: backend.index(typed),
        "native_buffer_reuse": lambda: tree.kth_many(rows),
        "native_buffer": lambda: backend.index(typed).kth_many(rows),
    }
    for name in ("partition", "histogram", "banked", "blocked"):
        if name == "partition" or allow_histogram:
            methods[name + "_total"] = lambda n=name: direct.direct(data, windows, n)
            methods[name + "_buffer"] = lambda n=name: direct.direct(typed, rows, n)

    if len(windows) == 1:
        i, j, k = windows[0]
        for name in ("partition", "histogram", "banked"):
            if name == "partition" or allow_histogram:
                methods[name + "_slice_total"] = lambda n=name: direct.direct(
                    data[i:j], [(0, j-i, k)], n)

    reference_bytes = None
    if np is not None:
        values = np.array(data, dtype=np.int64)
        queries = np.array(windows, dtype=np.int64)

        def partition(arr):
            return [int(np.partition(arr[i:j], k)[k]) for i, j, k in windows]

        def histogram(arr):
            return [int(np.bincount(arr[i:j]).cumsum().searchsorted(k + 1))
                    for i, j, k in windows]

        methods.update(
            numpy_partition_total=lambda: partition(np.array(data, dtype=np.int64)),
            numpy_partition_buffer=lambda: partition(values),
        )
        if allow_histogram:
            methods.update(
                numpy_histogram_total=lambda: histogram(np.array(data, dtype=np.int64)),
                numpy_histogram_buffer=lambda: histogram(values),
            )
        if shape == "short" or len(windows) == 1:
            # Converting the full input can waste work for sparse access.
            methods["numpy_partition_slices_total"] = lambda: [
                int(np.partition(np.array(data[i:j], dtype=np.int64), k)[k])
                for i, j, k in windows]
            if allow_histogram:
                methods["numpy_histogram_slices_total"] = lambda: [
                    int(np.bincount(np.array(data[i:j], dtype=np.int64))
                        .cumsum().searchsorted(k + 1)) for i, j, k in windows]
        if reference_index is not None:
            packed = reference_index.from_numpy(values)
            reference_bytes = packed.routing_bytes
            methods.update(
                ref_numpy_build=lambda: reference_index.from_numpy(
                    np.array(data, dtype=np.int64)),
                ref_numpy_reuse=lambda: packed.kth_numpy(queries),
                ref_numpy_total=lambda: reference_index.from_numpy(
                    np.array(data, dtype=np.int64)).kth_numpy(
                        np.array(windows, dtype=np.int64)),
                ref_numpy_buffer=lambda: reference_index.from_numpy(values).kth_numpy(queries),
            )

    rng = random.Random(912 + len(windows))
    timings = {key: [] for key in methods}
    for rep in range(trials + 1):
        names = list(methods)
        rng.shuffle(names)
        for name in names:
            answer = None
            start = time.perf_counter_ns()
            answer = methods[name]()
            elapsed = time.perf_counter_ns() - start
            if name.endswith("_build"):
                answer = (answer.kth_numpy(queries) if name.startswith("ref_")
                          else answer.kth_many(windows))
            target = (typed if name == "native_sample_pack" else
                      flat if name == "native_query_pack" else expected)
            if answer != target:
                raise AssertionError((shape, name, rep))
            if rep:
                timings[name].append(elapsed)
    med = {k: statistics.median(v) for k, v in timings.items()}
    comparisons = {}
    for suffix in ("total", "buffer"):
        native = "native_" + suffix
        controls = [k for k in med if k.endswith("_" + suffix) and k != native]
        best = min(controls, key=med.get)
        comparisons[suffix] = {
            "fastest_control": best,
            "control_over_native": round(med[best] / med[native], 4),
            "all_over_native": {k: round(med[k] / med[native], 4) for k in controls},
        }
    return {
        "shape": shape, "queries": len(windows),
        "lengths": [min(j-i for i, j, k in windows), max(j-i for i, j, k in windows)],
        "window_elements": sum(j-i for i, j, k in windows),
        "distinct": tree.distinct, "routing_bytes": tree.routing_bytes,
        "reference_routing_bytes": reference_bytes,
        "checked_answers_sha256": hashlib.sha256(json.dumps(expected).encode()).hexdigest(),
        "median_ms": {k: round(v / 1e6, 6) for k, v in med.items()},
        "comparisons": comparisons, "samples_ns": timings,
    }


def timed(call):
    start = time.perf_counter_ns()
    value = call()
    return value, round((time.perf_counter_ns() - start) / 1e6, 6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=32768)
    parser.add_argument("--queries", type=int, default=256)
    parser.add_argument("--trials", type=int, default=5)
    parser.add_argument("--large", action="store_true", help="also time a 4x wide batch")
    parser.add_argument("--numpy", action="store_true", help="include installed NumPy 2+")
    parser.add_argument("--reference-index", action="store_true",
                        help="include the optional installed speedups.RangeIndex NumPy path")
    args = parser.parse_args()
    if args.n < 64 or args.queries < 1 or args.trials < 1:
        parser.error("use at least 64 samples, one query and one trial")
    if args.reference_index and not args.numpy:
        parser.error("--reference-index also needs --numpy")
    cxx = compiler()
    if not cxx:
        parser.error("no C++17 compiler found")
    version = subprocess.check_output([cxx, "--version"], text=True).splitlines()[0]
    np = reference = None
    setup = {}
    if args.numpy:
        for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                    "VECLIB_MAXIMUM_THREADS"):
            os.environ[key] = "1"
        np, setup["numpy_import"] = timed(lambda: __import__("numpy"))
        if args.reference_index:
            reference, setup["reference_import"] = timed(
                lambda: __import__("speedups", fromlist=["RangeIndex"]).RangeIndex)
    report = {
        "python": platform.python_version(), "architecture": platform.machine(),
        "system": platform.system(), "compiler": version,
        "numpy": np.__version__ if np is not None else None,
        "reference_index": reference is not None,
        "samples": args.n, "trials": args.trials, "seed": 1388,
        "setup_ms": setup, "cases": [],
    }
    with TemporaryDirectory() as tmp:
        path, setup["compile"] = timed(lambda: build(Path(tmp) / "index.so", cxx))
        backend, setup["load"] = timed(lambda: Backend(path))
        controls, setup["compile_controls"] = timed(
            lambda: build(Path(tmp) / "controls.so", cxx, compare=True))
        direct, setup["load_controls"] = timed(lambda: Backend(controls))
        workloads = [("wide", 1), ("short", args.queries),
                     ("wide", args.queries), ("signed", args.queries)]
        if args.large:
            workloads.append(("wide", 4 * args.queries))
        for shape, count in workloads:
            data, windows = inputs(args.n, count, shape)
            report["cases"].append(case(backend, direct, data, windows, shape,
                                        args.trials, np, reference))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
