"""Measure the same automatic choice on unrelated pure Python workloads."""
import argparse
from collections import Counter
from datetime import datetime
from functools import cache
import hashlib
import json
import math
import platform
import random
import statistics
import sys
import time
import unicodedata
import zlib
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from speedups import AdaptiveMap


def read_json(blob):
    return sum(x["qty"] * x["unit"] for x in json.loads(blob))


def read_xml(blob):
    return tuple(int(row.get("qty")) for row in ElementTree.fromstring(blob))


def unpack(blob):
    return hashlib.blake2b(zlib.decompress(blob), digest_size=16).digest()


def normalize(label):
    return " ".join(unicodedata.normalize("NFKC", label).casefold().split())


def parse_time(label):
    return datetime.strptime(label, "%Y-%m-%d %H:%M:%S")


def fixtures():
    rng = random.Random(33018)

    def mix(values, count):
        out = [values[i % len(values)] for i in range(count)]
        rng.shuffle(out)
        return out

    yield "cheap_unique", abs, list(range(-100000, 0))
    yield "cheap_repeated", abs, mix(list(range(-16, 0)), 100000)
    labels = ["  Café   COTON " + str(i) + "  Ｃｏｌｏｕｒ  " for i in range(16)]
    yield "unicode_labels", normalize, mix(labels, 16384)
    stamps = [f"2026-07-{i//24+1:02d} {i%24:02d}:36:00" for i in range(256)]
    yield "timestamps", parse_time, mix(stamps, 4096)
    boxes = [json.dumps([{"qty": (i + j) % 7, "unit": j} for j in range(64)]).encode()
             for i in range(7)]
    yield "json_totals", read_json, mix(boxes, 2048)
    manifests = ["<delivery>" + "".join(f'<sku qty="{i+j}"/>' for j in range(16))
                 + "</delivery>" for i in range(64)]
    yield "xml_manifest", read_xml, mix(manifests, 2048)
    # The same data in distinct objects also exercises value-based matching.
    blocks = [zlib.compress(rng.randbytes(16384), 1) for _ in range(256)]
    yield "compressed_blocks", unpack, [memoryview(b).tobytes() for b in mix(blocks[:32], 1024)]
    yield "compressed_unique", unpack, blocks
    numbers = [rng.getrandbits(8192) for _ in range(64)]
    yield "integer_roots", math.isqrt, mix(numbers, 2048)
    yield "unique_then_hot", read_xml, manifests + [manifests[0]] * 1984
    yield "hot_then_unique", abs, [7] * 64 + list(range(8, 100008))


def evaluate(method, fn, data):
    if method == "plain":
        return list(map(fn, data)), len(data), "plain"
    if method == "grouped":
        by_key = dict.fromkeys(data)
        for key in by_key:
            by_key[key] = fn(key)
        return [by_key[k] for k in data], len(by_key), "grouped"
    if method == "cache":
        wrapped = cache(fn)
        try:
            result = list(map(wrapped, data))
            misses = wrapped.cache_info().misses
        finally:
            wrapped.cache_clear()
        return result, misses, "cache"
    operation = AdaptiveMap(fn)
    values = operation(data)
    stats = operation.last
    return values, stats.evaluations, stats.strategy


def measure(label, fn, data, trials, rng):
    # Timings deliberately cover reused objects. Hashes are warm on all paths.
    n = len(set(data))
    expected = list(map(fn, data))
    samples = {method: [] for method in ("plain", "grouped", "cache", "auto")}
    order = list(samples)
    routes, saved = Counter(), []
    for trial in range(trials + 1):
        rng.shuffle(order)
        for name in order:
            answers = None
            start = time.perf_counter_ns()
            answers, calls, route = evaluate(name, fn, data)
            elapsed = time.perf_counter_ns() - start
            if answers != expected or not n <= calls <= len(data):
                raise AssertionError((name, label, route))
            if trial:
                samples[name].append(elapsed)
                if name == "auto":
                    routes[route] += 1
                    saved.append(len(data) - calls)
    medians = {name: statistics.median(ns) for name, ns in samples.items()}
    best = min(("plain", "grouped", "cache"), key=medians.get)
    return {"name": label, "inputs": len(data), "distinct": n, "paths": dict(routes),
            "avoided": [min(saved), max(saved)],
            "median_ms": {k: round(t / 1e6, 6) for k, t in medians.items()},
            "vs_plain": round(medians["plain"] / medians["auto"], 3),
            "best_fixed_for_case": best,
            "vs_best_fixed": round(medians[best] / medians["auto"], 3),
            "samples_ns": samples}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--trials", type=int, default=7)
    args = p.parse_args()
    if args.trials < 1:
        p.error("trials must be positive")
    rng = random.Random(924)
    report = {"python": platform.python_version(), "system": platform.system(),
              "architecture": platform.machine(), "trials": args.trials, "seed": 33018,
              "order_seed": 924, "hashes_warm": True,
              "tasks": [measure(name, fn, data, args.trials, rng) for name, fn, data in fixtures()]}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
