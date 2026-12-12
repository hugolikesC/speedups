#!/usr/bin/env python3
"""Benchmark complete top-k searches on reproducible or local text.

All implementations score the same documents and queries. No result cache,
network, or automatic compilation. Use --native-library for local C++ runs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

if __package__:
    from .data import workload
    from .oracle import BruteBM25
    from .search import read_documents, read_lines
    from .sparse import SparseBM25, search_batch
else:
    from data import workload
    from oracle import BruteBM25
    from search import read_documents, read_lines
    from sparse import SparseBM25, search_batch


def _build(factory, *args, **kwargs):
    start = time.perf_counter_ns()
    value = factory(*args, **kwargs)
    return value, (time.perf_counter_ns() - start) / 1e6


def _digest(rows) -> str:
    h = hashlib.sha256()
    for hits in rows:
        for doc, score in hits:
            h.update(f"{doc},{score.hex()};".encode("ascii"))
        h.update(b"\n")
    return h.hexdigest()


def _timed_group(queries, methods, repeat: int, target_ms: float) -> dict:
    """Warm, verify and time whole batches with rotating method order."""
    loops = {}
    expected = None
    samples = {name: [] for name in methods}
    cpu_samples = {name: [] for name in methods}
    for name, fn in methods.items():
        result = fn(queries)
        digest = _digest(result)
        if expected is None:
            expected = digest
        if digest != expected:
            raise AssertionError(f"{name} produced different ranks or binary64 scores")
        # The warm call may allocate thread-local scratch or masks.
        start = time.perf_counter_ns()
        result = fn(queries)
        elapsed = time.perf_counter_ns() - start
        if _digest(result) != expected:
            raise AssertionError(f"{name} changed its results during calibration")
        loops[name] = min(256, max(1, math.ceil(target_ms * 1e6 / max(1, elapsed))))

    names = list(methods)
    for r in range(repeat):
        i = r % len(names)
        for name in names[i:] + names[:i]:
            fn = methods[name]
            n = loops[name]
            count = n * len(queries)
            cpu = time.process_time_ns()
            start = time.perf_counter_ns()
            for _ in range(n):
                result = fn(queries)
            wall = time.perf_counter_ns() - start
            cpu = time.process_time_ns() - cpu
            samples[name].append(wall / (1000 * count))
            cpu_samples[name].append(cpu / (1000 * count))
            if _digest(result) != expected:
                raise AssertionError(f"{name} changed its results during timing")

    result = {}
    reference = statistics.median(samples["scan"])
    inverted = statistics.median(samples["inverted"])
    for name, values in samples.items():
        median = statistics.median(values)
        result[name] = {
            "batch_repetitions": loops[name],
            "median_us": median,
            "min_us": min(values),
            "max_us": max(values),
            "median_cpu_us": statistics.median(cpu_samples[name]),
            "vs_scan": reference / median,
            "vs_inverted": inverted / median,
        }
    return {"queries": len(queries), "sha256": expected, "timings": result}


def _work(index: SparseBM25, queries: list[str], k: int) -> dict:
    plans = Counter()
    total = Counter()
    for query in queries:
        _, stats = index.explain(query, k)
        plans[stats.plan] += 1
        for key in ("total_postings", "scored_docs", "lookups", "score_adds",
                    "packed_comparisons", "blocks_examined", "blocks_scored"):
            total[key] += getattr(stats, key)
    return {"plans": dict(plans), "totals": dict(total)}


def _payload(index: SparseBM25) -> dict:
    """Explain compact buffers separately from total process memory."""
    postings = blocks = packed = heads = 0
    for p in index.postings.values():
        postings += len(p.ids) * p.ids.itemsize + len(p.impacts) * p.impacts.itemsize
        if p.blocks is not None:
            blocks += sum(len(a)*a.itemsize for a in (p.blocks.offsets, p.blocks.maxima))
        if p.packed is not None:
            packed += sys.getsizeof(p.packed)
        heads += len(p.head)
    return {"posting_array_bytes": postings, "block_array_bytes": blocks,
            "packed_int_bytes": packed, "head_pairs": heads}


def _one_at_a_time(fn, k):
    return lambda queries: [fn(q, k) for q in queries]


def _cold_batch(docs, groups, k):
    """One query per group. Include complete construction, ranking and teardown."""
    queries = [qs[0] for qs in groups.values()]

    def full(cls):
        index = cls(docs)
        return [index.search(query, k) for query in queries]

    methods = {"scan": lambda: full(BruteBM25),
               "sparse": lambda: full(SparseBM25),
               "restricted": lambda: search_batch(docs, queries, k)}
    samples = {key: [] for key in methods}
    expected = None
    names = list(methods)
    for i in range(len(names)):
        for name in names[i:] + names[:i]:
            start = time.perf_counter_ns()
            answer = methods[name]()
            samples[name].append((time.perf_counter_ns() - start) / 1e6)
            digest = _digest(answer)
            if expected is None:
                expected = digest
            if digest != expected:
                raise AssertionError(f"{name} disagreed on the one-shot batch")
    return {"queries": len(queries), "rounds": len(names), "sha256": expected,
            "median_ms": {m: statistics.median(v) for m, v in samples.items()}}


def benchmark(args) -> dict:
    t0 = time.perf_counter_ns()
    if args.text or args.jsonl:
        docs = list(read_documents(args.text or args.jsonl, jsonl=bool(args.jsonl),
                                   field=args.field))
        groups = {"local": list(read_lines(args.queries))}
        if not groups["local"]:
            raise ValueError("empty query file")
        source = {"kind": "local"}
    elif args.notices:
        if __package__:
            from .data import natural
        else:
            from data import natural
        docs, groups = natural(args.documents, seed=args.seed, per_group=args.per_group)
        source = {"kind": "notices", "seed": args.seed, "per_group": args.per_group}
    else:
        docs, groups = workload(args.documents, seed=args.seed, tokens=args.tokens,
                                per_group=args.per_group)
        source = {"kind": "synthetic", "tokens": args.tokens, "seed": args.seed,
                  "per_group": args.per_group}
    ingestion_ms = (time.perf_counter_ns() - t0) / 1e6
    k = args.k
    cold = _cold_batch(docs, groups, k) if args.cold_batch else None
    oracle, scan_ms = _build(BruteBM25, docs)
    sparse, sparse_ms = _build(SparseBM25, docs)
    methods = {"scan": _one_at_a_time(oracle.search, k),
               "inverted": _one_at_a_time(sparse.search_unpruned, k),
               "sparse": _one_at_a_time(sparse.search, k)}
    builds = {"scan": scan_ms, "sparse": sparse_ms}
    if args.no_packed_compare:
        plain, builds["no_packed"] = _build(SparseBM25, docs, packed=False)
        methods["no_packed"] = _one_at_a_time(plain.search, k)
    if args.native_library:
        if __package__:
            from .native import NativeBM25
        else:
            from native import NativeBM25
        native, extra = _build(NativeBM25, sparse, args.native_library)
        builds["native_extra"] = extra
        builds["native_total"] = sparse_ms + extra
        methods["native_scan"] = _one_at_a_time(native.search_scan, k)
        methods["native"] = _one_at_a_time(native.search, k)
        methods["native_scan_b"] = lambda queries: native.search_many_scan(queries, k)
        methods["native_batch"] = lambda queries: native.search_many(queries, k)

    results = {}
    for name, queries in groups.items():
        result = _timed_group(queries, methods, args.repeat, args.target_ms)
        result["work"] = _work(sparse, queries, k)
        results[name] = result

    # A weighted summary preserves the actual input mix. Averaging per-query
    # ratios would make a group of very fast lookups dominate the headline.
    count = sum(r["queries"] for r in results.values())
    means = {name: sum(g["queries"] * g["timings"][name]["median_us"]
                       for g in results.values()) / count for name in methods}
    summary = {}
    for name, mean in means.items():
        cost = (builds["native_total"] if name.startswith("native") else
                builds.get(name, sparse_ms))
        saving = means["scan"] - mean
        extra_build = max(0.0, cost - scan_ms)
        summary[name] = {"weighted_us": mean, "vs_scan": means["scan"] / mean,
                         "vs_inverted": means["inverted"] / mean,
                         "estimated_break_even_queries": (
                             math.ceil(1000 * extra_build / saving) if saving > 0 else None)}
        if name in ("native", "native_batch"):
            base = "native_scan" if name == "native" else "native_scan_b"
            summary[name]["vs_native_scan"] = means[base] / mean
    return {
        "python": platform.python_version(), "implementation": platform.python_implementation(),
        "architecture": platform.machine(), "platform": sys.platform,
        "input": {**source, "documents": sparse.n, "terms": len(sparse.postings),
                  "nonzeros": sparse.nnz, "k": k, "queries": count},
        "repeat": args.repeat, "target_ms": args.target_ms, "ingest_ms": ingestion_ms,
        "build_ms": builds, "buffers": _payload(sparse), "groups": results, "summary": summary,
        "cold_batch": cold,
    }


def _show(report: dict) -> None:
    x = report["input"]
    print(f"{report['implementation']} {report['python']} on {report['platform']} "
          f"{report['architecture']} | {x['documents']:,} documents | {x['terms']:,} terms | "
          f"{x['nonzeros']:,} postings | {x['queries']} queries | k={x['k']}")
    print("Build time (ms)   " + "   ".join(f"{name} {v:.2f}" for name, v in report["build_ms"].items()))
    if report["cold_batch"]:
        cold = report["cold_batch"]
        print(f"Build + {cold['queries']} queries + teardown (median ms)   "
              + "   ".join(f"{name} {v:.2f}" for name, v in cold["median_ms"].items()))
    print(f"Median microseconds per query across {report['repeat']} rounds")
    names = list(report["summary"])
    print(f"{'group':<14}" + "".join(f"{t:>15}" for t in names))
    for group, values in report["groups"].items():
        print(f"{group:<14}" + "".join(f"{values['timings'][t]['median_us']:>15.2f}" for t in names))
    for key in ("weighted_us", "vs_scan", "vs_inverted"):
        print(f"{key:<14}" + "".join(f"{report['summary'][t][key]:>15.2f}" for t in names))
    if "native" in names:
        print("Relative to native full scan  "
              f"single {report['summary']['native']['vs_native_scan']:.2f}x   "
              f"batch {report['summary']['native_batch']['vs_native_scan']:.2f}x")
    print("All ranked IDs and binary64 scores agreed on every group.")
    print("Use --json for timing ranges, work counts, buffer sizes and result digests.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--documents", type=int, default=4096)
    parser.add_argument("--tokens", type=int, default=64)
    parser.add_argument("--per-group", type=int, default=12)
    parser.add_argument("--seed", type=int, default=1729)
    parser.add_argument("-k", type=int, default=5)
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--target-ms", type=float, default=2.0,
                        help="calibrate method loops towards this minimum per round")
    parser.add_argument("--native-library", type=Path)
    parser.add_argument("--cold-batch", action="store_true",
                        help="also time rebuilding for the first query of each group")
    parser.add_argument("--no-packed-compare", action="store_true",
                        help="also time an index built with packed=False")
    parser.add_argument("--json", action="store_true", help="emit a detailed JSON report")
    local = parser.add_mutually_exclusive_group()
    local.add_argument("--notices", action="store_true",
                       help="use generated short notices and natural-language queries")
    local.add_argument("--text", help="custom local corpus of one document per line")
    local.add_argument("--jsonl", help="custom corpus of JSON strings or objects")
    parser.add_argument("--field", default="text", help="text field in JSON objects")
    parser.add_argument("--queries", help="file with one custom query per line")
    args = parser.parse_args(argv)
    if (min(args.documents, args.tokens, args.per_group, args.repeat) < 1
            or args.k < 0 or args.target_ms < 0 or not math.isfinite(args.target_ms)):
        parser.error("sizes and repeats must be positive, k and target-ms nonnegative")
    if bool(args.text or args.jsonl) != bool(args.queries):
        parser.error("a local corpus and --queries must be supplied together")
    if args.queries == "-" and "-" in (args.text, args.jsonl):
        parser.error("stdin can only supply one input")
    report = benchmark(args)
    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
    else:
        _show(report)


if __name__ == "__main__":
    main()
