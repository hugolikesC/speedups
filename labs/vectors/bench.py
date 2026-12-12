"""Reproducible, single-process top-k comparison on signed dense vectors."""
from __future__ import annotations

import argparse
import heapq
import math
import operator
import platform
import random
import statistics
import subprocess
import sys
from array import array
from pathlib import Path
from time import perf_counter_ns, process_time_ns

from dense import DenseIndex, _library


def inputs(case, n, d, q, block, seed):
    """Dyadic coordinates keep the separate Python reference reproducible."""
    rng = random.Random(seed)
    def random_vector():
        return array("f", ((rng.getrandbits(11)-1024)/1024 for _ in range(d)))

    if case == "uniform":
        values = array("f", ((rng.getrandbits(11)-1024)/1024 for _ in range(n*d)))
        return values, [random_vector() for _ in range(q)]
    centers = [random_vector() for _ in range((n+block-1)//block)]
    def jitter(c):
        return array("f", (x+(rng.getrandbits(11)-1024)/32768 for x in c))
    rows = [jitter(centers[j//block]) for j in range(n)]
    queries = [jitter(centers[rng.randrange(len(centers))]) for _ in range(q)]
    if case == "shuffled":
        rng.shuffle(rows)
    values = array("f")
    for r in rows:
        values.extend(r)
    return values, queries


class HeapScan:
    """Simple Python double-arithmetic scan for these seeded dyadic inputs."""
    def __init__(self, values, d, metric):
        self.rows = [values[j:j+d] for j in range(0, len(values), d)]
        self.cosine = metric == "cosine"
        if self.cosine:
            self.norms = [math.sqrt(sum(map(operator.mul, r, r))) for r in self.rows]

    def search(self, q, k):
        if self.cosine:
            nq = math.sqrt(sum(map(operator.mul, q, q)))
            def score(i):
                scale = nq*self.norms[i]
                return sum(map(operator.mul, self.rows[i], q))/scale if scale else 0.0
        else:
            def score(i):
                return sum(map(operator.mul, self.rows[i], q))
        return heapq.nlargest(k, range(len(self.rows)), key=score)


def timed(function):
    cpu = process_time_ns()
    start = perf_counter_ns()
    result = function()
    elapsed = perf_counter_ns()-start
    used = process_time_ns()-cpu
    return result, elapsed, used


def run(args, case):
    n, d, k, size = args.rows, args.dimension, args.k, args.block
    a, queries = inputs(case, n, d, args.queries, size, args.seed)
    variants = [("rows64", "rows", "double", 0), ("rows", "rows", "auto", 0),
                ("panels", "packed", "auto", 0), ("grouped", "packed", "auto", size)]
    if args.python_only:
        variants = [("integer", "rows", "auto", 0)]
    build, indexes, stats, elapsed, cpu = {}, {}, {}, {}, {}
    reference = None
    for name, layout, precision, b in variants:
        def make():
            return DenseIndex.from_flat(a, d, metric=args.metric,
                                        backend="python" if args.python_only else "native",
                                        layout=layout, precision=precision, block_size=b)
        obj, build[name], _ = timed(make)
        indexes[name] = obj
        output, stats[name] = obj.search_many(queries, k, ids_only=args.ids_only, with_stats=True)
        if reference is None:
            reference = output
        elif output != reference:
            raise AssertionError(("mismatched result", name))
        elapsed[name], cpu[name] = [], []
    if args.reference:
        plain, setup, _ = timed(lambda: HeapScan(a, d, args.metric))
        ref = reference if args.ids_only else [[i for i,_ in group] for group in reference]
        for query, expected in zip(queries, ref):
            if plain.search(query,k) != expected:
                raise AssertionError("Python reference ordering differs on generated data")
        times = [timed(lambda: plain.search(queries[0], k))[1] for _ in range(3)]
        print(f"Python heap setup {setup/1e6:.3f} ms, first-query median "
              f"{statistics.median(times)/1e3:.2f} us, all IDs matched")

    names = list(indexes)
    for step in range(args.repeat):
        order = step % len(names)
        for name in names[order:]+names[:order]:
            obj = indexes[name]
            def search():
                for _ in range(args.inner):
                    obj.search_many(queries, k, ids_only=args.ids_only)
            _, wall, used = timed(search)
            elapsed[name].append(wall/(len(queries)*args.inner))
            cpu[name].append(used/(len(queries)*args.inner))
    medians = {name: statistics.median(times) for name,times in elapsed.items()}
    best = min((name for name in names if name != "grouped"), key=medians.get)
    check_label = "exact integer fallback" if args.python_only else "exact outputs matched"
    print(f"{case} n={n} d={d} queries={len(queries)} k={k} metric={args.metric} "
          f"ids_only={args.ids_only} block_size={size} {check_label}")
    print("method   build_ms index_MiB wall_us/q cpu_us/q skipped_pct filter_pct double_pairs exact_pairs")
    for name in names:
        s = stats[name]
        skipped = 100*s["skipped_rows"]/(n*len(queries))
        filtered = 100*s["filtered_rows"]/(n*len(queries))
        print(f"{name:<8} {build[name]/1e6:8.3f} {indexes[name].nbytes/2**20:9.3f}"
              f" {medians[name]/1e3:9.2f} {statistics.median(cpu[name])/1e3:8.2f}"
              f" {skipped:11.2f} {filtered:10.2f} {str(s['double_rechecks']):>12}"
              f" {str(s['exact_rechecks']):>11}")
    if not args.python_only:
        gain = medians[best]-medians["grouped"]
        breakeven = (math.ceil(max(0,build["grouped"]-build[best])/gain)
                     if gain>0 else "none")
        print(f"rows/panels {medians['rows']/medians['panels']:.2f}x, "
              f"best full scan ({best})/grouped {medians[best]/medians['grouped']:.2f}x, "
              f"estimated grouped build payback in queries {breakeven}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in [("rows",4096), ("dimension",128), ("queries",8), ("k",10),
                          ("block",128), ("repeat",7), ("inner",3), ("seed",10273)]:
        parser.add_argument("--"+name, type=int, default=default)
    parser.add_argument("--case", choices=["uniform","clustered","shuffled","all"], default="all")
    parser.add_argument("--metric", choices=["cosine","dot"], default="cosine")
    parser.add_argument("--ids-only", action="store_true")
    parser.add_argument("--reference", action="store_true",
                        help="also check all IDs against a float Python heap scan and time query 1")
    parser.add_argument("--python-only", action="store_true", help="time the exact stdlib fallback")
    parser.add_argument("--all", action="store_true", help="also run binary, sparse and signed-byte benchmarks")
    args = parser.parse_args()
    if min(args.rows,args.dimension,args.queries,args.k,args.block,args.repeat,args.inner)<1:
        parser.error("all dimensions, counts and cutoffs must be positive")
    if args.block%8:
        parser.error("block must be a multiple of 8")
    print(f"Python {platform.python_version()} {platform.system()} {platform.machine()} "
          f"seed={args.seed} rounds={args.repeat} inner={args.inner}", flush=True)
    if not args.python_only:
        (lib, reason), compile_time, _ = timed(_library)
        if not lib:
            parser.error(f"native build unavailable ({reason}). Use --python-only with small sizes.")
        print(f"build and load {compile_time/1e6:.1f} ms, NEON {bool(lib.vl_neon())}")
    for case in (["uniform","clustered","shuffled"] if args.case=="all" else [args.case]):
        run(args, case)
    if args.all:
        folder = Path(__file__).resolve().parent
        subprocess.run([sys.executable, "-B", "binary/bench.py"], cwd=folder, check=True)
        subprocess.run([sys.executable, "-B", "sparse/bench.py", "--rounds", "5"], cwd=folder,
                       check=True)
        if not args.python_only:
            subprocess.run([sys.executable, "-B", "int8/run.py", "--bench-only"], cwd=folder,
                           check=True)


if __name__ == "__main__":
    main()
