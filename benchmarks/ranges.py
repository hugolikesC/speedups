"""Compare exact range selection with sorting and optional NumPy baselines."""
import argparse
import hashlib
import json
import platform
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from speedups import RangeIndex


def inputs(n, queries, shape, rng):
    # Integer durations in ticks, a mixture of typical and rare slow observations.
    data = [rng.randrange(256) if rng.random() < .95 else rng.randrange(256, 2048)
            for _ in range(n)]
    windows = []
    for q in range(queries):
        length = rng.randint(n // 4, 3 * n // 4) if shape == "wide" else rng.randint(8, 32)
        i = rng.randint(0, n - length)
        percentile = (50, 90, 99)[q % 3]
        k = (percentile * length + 99) // 100 - 1
        windows.append((i, i + length, k))
    return data, windows


def test_case(data, windows, shape, trials, np, rng):
    index = RangeIndex(data)

    def indexed(tree):
        return [tree.kth(i, j, k) for i, j, k in windows]

    def direct():
        return [sorted(data[i:j])[k] for i, j, k in windows]

    reference = direct()
    methods = {
        "sort": direct,
        "index_build": lambda: RangeIndex(data),
        "index_warm": lambda: indexed(index),
        "index_total": lambda: indexed(RangeIndex(data)),
    }
    if np is not None:
        values = np.array(data, dtype=np.int64)
        queries = np.array(windows, dtype=np.int64)
        packed = RangeIndex.from_numpy(values)

        def partition(arr):
            return [int(np.partition(arr[i:j], k)[k]) for i, j, k in windows]

        def histogram(arr):
            return [int(np.bincount(arr[i:j]).cumsum().searchsorted(k + 1))
                    for i, j, k in windows]

        methods.update(
            array_index_build=lambda: RangeIndex.from_numpy(np.array(data, dtype=np.int64)),
            array_index_warm=lambda: packed.kth_numpy(queries),
            array_index_total=lambda: RangeIndex.from_numpy(
                np.array(data, dtype=np.int64)
            ).kth_numpy(np.array(windows, dtype=np.int64)),
            partition_warm=lambda: partition(values),
            partition_total=lambda: partition(np.array(data, dtype=np.int64)),
            histogram_warm=lambda: histogram(values),
            histogram_total=lambda: histogram(np.array(data, dtype=np.int64)),
        )
    times = {name: [] for name in methods}
    for rep in range(trials + 1):
        names = list(methods)
        rng.shuffle(names)
        for name in names:
            value = None
            start = time.perf_counter_ns()
            value = methods[name]()
            elapsed = time.perf_counter_ns() - start
            if name.endswith("index_build"):
                value = indexed(value)
            if value != reference:
                raise AssertionError((shape, name, rep))
            if rep:
                times[name].append(elapsed)
    medians = {key: statistics.median(row) for key, row in times.items()}
    ratios = {"sort_over_index_total": medians["sort"] / medians["index_total"],
              "sort_over_index_warm": medians["sort"] / medians["index_warm"]}
    if np is not None:
        for method in ("partition", "histogram"):
            for timing in ("total", "warm"):
                ratios[f"{method}_over_index_{timing}"] = (
                    medians[f"{method}_{timing}"] / medians[f"index_{timing}"]
                )
                ratios[f"{method}_over_array_index_{timing}"] = (
                    medians[f"{method}_{timing}"] / medians[f"array_index_{timing}"]
                )
        ratios["sort_over_array_index_total"] = medians["sort"] / medians["array_index_total"]
        ratios["sort_over_array_index_warm"] = medians["sort"] / medians["array_index_warm"]
    return {"shape": shape, "window_count": len(windows),
            "lengths": [min(j - i for i, j, k in windows), max(j - i for i, j, k in windows)],
            "values_across_windows": sum(j - i for i, j, k in windows),
            "distinct": index.distinct, "routing_bytes": index.routing_bytes,
            "checked_answers_sha256": hashlib.sha256(json.dumps(reference).encode()).hexdigest(),
            "median_ms": {k: round(v / 1e6, 6) for k, v in medians.items()},
            "ratios": {k: round(v, 3) for k, v in ratios.items()},
            "samples_ns": times}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=32768)
    parser.add_argument("--queries", type=int, default=256)
    parser.add_argument("--trials", type=int, default=5)
    parser.add_argument("--numpy", action="store_true", help="include installed NumPy 2+")
    a = parser.parse_args()
    if a.n < 64 or a.queries < 1 or a.trials < 1:
        parser.error("use at least 64 samples, one query and one timed trial")
    np = None
    if a.numpy:
        import numpy as np
    report = {"python": platform.python_version(), "architecture": platform.machine(),
              "system": platform.system(), "numpy": np.__version__ if np is not None else None,
              "samples": a.n, "trials": a.trials, "seed": 1388, "cases": []}
    for shape, count in (("wide", 1), ("short", a.queries), ("wide", a.queries)):
        data, windows = inputs(a.n, count, shape, random.Random(report["seed"]))
        report["cases"].append(test_case(data, windows, shape, a.trials, np,
                                         random.Random(912 + count)))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
