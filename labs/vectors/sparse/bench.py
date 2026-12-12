"""Deterministic comparison with two full-scan dictionary baselines."""

from __future__ import annotations

import argparse
import heapq
import math
import random
import sys
import time
from statistics import median

if __package__:
    from .index import SparseVectorIndex, _entries, _unit
else:
    from index import SparseVectorIndex, _entries, _unit


class Scan:
    """Precompute both metrics and use only a k-element min-heap per query."""

    def __init__(self, rows, dimension):
        self.dimension = dimension
        self.raw, self.unit = [], []
        for row in rows:
            items = _entries(row, dimension)
            self.raw.append(dict(items))
            self.unit.append({j: u for (j, _), u in zip(items, _unit(items))})

    def search(self, query, k, metric, skip):
        items = _entries(query, self.dimension)
        if metric == "cosine":
            items = [(j, u) for (j, _), u in zip(items, _unit(items))]
            rows = self.unit
        else:
            rows = self.raw
        if not k:
            return []
        disjoint = {j for j, _ in items}.isdisjoint if skip else None
        heap = []
        for i, row in enumerate(rows):
            if disjoint and disjoint(row):
                score = 0.0
            else:
                score = math.fsum(q * row[j] for j, q in items if j in row)
            # Traversal is in input order. A later tie cannot displace
            # any equally scored row already in a full heap.
            if len(heap) < k:
                heapq.heappush(heap, (score, -i))
            elif score > heap[0][0]:
                heapq.heapreplace(heap, (score, -i))
        return [(-neg_i, s) for s, neg_i in sorted(heap, reverse=True)]


def sample(n, width, dimension, seed, shared=0):
    rng = random.Random(seed)
    weights = (-3, -2, -1, 1, 2, 3)
    forced = list(range(shared))
    pool = range(shared, dimension)
    return [{j: rng.choice(weights) for j in forced + rng.sample(pool, width - shared)}
            for _ in range(n)]


def measure(functions, rounds, scale):
    """Median elapsed milliseconds per operation, rotating the order."""
    times = [[] for _ in functions]
    for r in range(rounds):
        for offset in range(len(functions)):
            j = (r + offset) % len(functions)
            start = time.perf_counter_ns()
            result = functions[j]()
            elapsed = time.perf_counter_ns() - start
            times[j].append(elapsed / (scale * 1_000_000))
            del result  # exclude destruction of completed outputs and indexes
    return [median(samples) for samples in times]


def scenario(n, width, dimension, query_count, k, rounds, seed, shared=0):
    rows = sample(n, width, dimension, seed, shared)
    queries = sample(query_count, width, dimension, seed + 1, shared)
    scan = Scan(rows, dimension)
    index = SparseVectorIndex(rows, dimension)
    scan_build, index_build = measure(
        [lambda: Scan(rows, dimension), lambda: SparseVectorIndex(rows, dimension)],
        rounds, 1)
    print(f"d={dimension} scan_build_ms={scan_build:.3f} "
          f"index_build_ms={index_build:.3f} nnz={index.nnz}")

    for metric in ("dot", "cosine"):
        def full():
            return [scan.search(q, k, metric, False) for q in queries]

        def filtered():
            return [scan.search(q, k, metric, True) for q in queries]

        def postings():
            return [index.search(q, k, metric) for q in queries]

        # Warm all three paths and match every ID and score before timing.
        if not full() == filtered() == postings():
            raise AssertionError(f"scan disagreement for {dimension=} {metric=}")
        counts = [index.search_with_stats(q, k, metric)[1] for q in queries]
        visited = sum(c.postings_visited for c in counts) / query_count
        touched = sum(c.rows_scored for c in counts) / query_count
        examined = sum(c.zero_candidates_examined for c in counts) / query_count
        full_ms, filtered_ms, index_ms = measure(
            [full, filtered, postings], rounds, query_count)
        best = min(full_ms, filtered_ms)
        excess = max(0, index_build - scan_build)
        saved = best - index_ms
        payback = str(math.ceil(excess / saved)) if saved > 0 else "none"
        print(f"  {metric:6s} full_ms={full_ms:.5f} filtered_ms={filtered_ms:.5f} "
              f"index_ms={index_ms:.5f} best_scan/index={best/index_ms:.2f}x "
              f"payback_queries={payback} postings={visited:.2f} "
              f"scored={touched:.2f} ({touched/n:.2%}) zero_checks={examined:.2f}")


def main(argv=()):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=2048)
    parser.add_argument("--width", type=int, default=12)
    parser.add_argument("--dimensions", type=int, nargs="+", default=[65536, 8192, 24, 12])
    parser.add_argument("--queries", type=int, default=12)
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--seed", type=int, default=19085)
    parser.add_argument("--shared", type=int, default=0,
                        help="number of features present in every row and query")
    args = parser.parse_args(argv)
    if min(args.rows, args.width, args.queries, args.k, args.rounds) < 1:
        parser.error("rows, width, queries, k and rounds must all be positive")
    if not 0 <= args.shared <= args.width:
        parser.error("shared must lie between zero and width")
    if min(args.dimensions) < args.width:
        parser.error("all dimensions must be at least width")
    print(f"Python {sys.version.split()[0]} seed={args.seed} rows={args.rows} "
          f"width={args.width} shared={args.shared} queries={args.queries} k={args.k} rounds={args.rounds}")
    print("Median build ms, median batch ms per query, mean postings and row counts.")
    for dimension in args.dimensions:
        scenario(args.rows, args.width, dimension, args.queries, args.k,
                 args.rounds, args.seed, args.shared)


if __name__ == "__main__":
    main(sys.argv[1:])
