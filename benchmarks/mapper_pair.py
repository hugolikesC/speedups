"""Pair the original and revised selectors on the first, now familiar test set."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import subprocess
import tempfile
from time import perf_counter_ns

from automap_holdout import workloads

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = {
    "before": ("d0404c3e4aa30ea880034b84c1832d1f85f91949",
               "f24550978d5b13fddb1ed00bd71597404891130b4f94b0fcbe6af52023186989"),
    "after": ("9aa661d9842e9a89180fcd388e3559765272036f",
              "fe0fd5bfb073bf3119f23a4026b015fd6fd5195b2841aacc07287d8a1c378da5"),
}


def load(folder, name):
    commit, expected = VERSIONS[name]
    source = subprocess.check_output(
        ["git", "show", f"{commit}:speedups/adaptive.py"], cwd=ROOT)
    if hashlib.sha256(source).hexdigest() != expected:
        raise RuntimeError(f"unexpected {name} source")
    path = folder / (name + ".py")
    path.write_bytes(source)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.AdaptiveMap


def measure(case, versions, rng):
    name, fn, make, ids = case
    expected = [fn(make(i)) for i in ids]
    unique = len({make(i) for i in ids})
    samples = []
    for pair in range(9):
        order = list(versions)
        rng.shuffle(order)
        for current in (order, list(reversed(order))):
            row = {}
            for method in current:
                inputs = [make(i) for i in ids]
                start = perf_counter_ns()
                operation = versions[method](fn)
                actual = operation(inputs)
                elapsed = perf_counter_ns() - start
                if actual != expected or not unique <= operation.last.evaluations <= len(ids):
                    raise AssertionError((method, name))
                row[method] = {"ns": elapsed, "saved": operation.last.avoided,
                               "path": operation.last.strategy}
                del inputs, operation, actual
            if pair:
                samples.append({"order": current, "batch": row})
    times = {m: median(r["batch"][m]["ns"] for r in samples) for m in versions}
    avoided = {m: median(r["batch"][m]["saved"] for r in samples) for m in versions}
    ratios = [r["batch"]["before"]["ns"] / r["batch"]["after"]["ns"] for r in samples]
    return {"case": name, "inputs": len(ids), "distinct": unique, "ns": times,
            "avoided": avoided, "ratio": times["before"] / times["after"],
            "paired_median": median(ratios), "wins": sum(x > 1 for x in ratios),
            "samples": samples}


def main():
    seed = 630491
    rng = Random(3081)
    with tempfile.TemporaryDirectory() as temp:
        methods = {m: load(Path(temp), m) for m in VERSIONS}
        cases = [measure(c, methods, rng) for c in workloads(seed)]
    print(json.dumps({"seed": seed, "python": platform.python_version(),
                      "machine": platform.machine(), "os": platform.system(),
                      "versions": VERSIONS, "cases": cases}, allow_nan=False))


if __name__ == "__main__":
    main()
