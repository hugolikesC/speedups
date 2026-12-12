"""Run the public dense, optional native, sparse and signed-byte checks."""
from __future__ import annotations

import argparse
from array import array
from itertools import chain
from pathlib import Path
import random
import subprocess
import sys
import unittest

from audit.check_dense import check as audit, check_blocks
from audit.oracle import rank
from dense import DenseIndex, _library

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def rejects(exception, call):
    try:
        call()
    except exception:
        return
    raise AssertionError(f"expected {exception} from {call}")


def contract(backend):
    args = dict(backend=backend)
    rejects(ValueError, lambda: DenseIndex([], **args))
    rejects(ValueError, lambda: DenseIndex([[]], **args))
    rejects(ValueError, lambda: DenseIndex([[1], [1, 2]], **args))
    rejects(ValueError, lambda: DenseIndex.from_flat([0, 1, 2], 2, **args))
    rejects(ValueError, lambda: DenseIndex([[1]], block_size=7, **args))
    rejects(ValueError, lambda: DenseIndex([[1]], precision="half", **args))
    rejects(TypeError, lambda: DenseIndex([b"abcd"], **args))
    empty = DenseIndex([], dimension=2, **args)
    require(empty.search([1, 2]) == [] and empty.search_many([]) == [], "empty")
    raw = array("f", [1, 2, 3, 4])
    obj = DenseIndex.from_flat(raw, 2, metric="dot", **args)
    raw[0] = 9
    require(obj.search([1, 1]) == [(1, 7.0), (0, 3.0)], "snapshot")
    require(obj.search_many([[1, 0], [0, 1]], 0) == [[], []], "zero cutoff")
    rejects(ValueError, lambda: obj.search([0], 0))
    rejects(ValueError, lambda: obj.search([0, 1], -1))
    rejects(TypeError, lambda: obj.search([0, 1], 1.5))
    rejects(ValueError, lambda: obj.search([0, 1], 0, "distance"))
    for value in (float("nan"), float("inf"), -float("inf"), 2.0**129):
        rejects(ValueError, lambda: DenseIndex([[value]], **args))
        rejects(ValueError, lambda: obj.search([0, value], 0))
    require(obj.search((v for v in [1, -1]), 2) == [(0, -1.0), (1, -1.0)], "ties")


def grouped_cases():
    # A later block has the best pivot, yet earlier rows tie at the cutoff.
    yield [[0, 1]] + [[1, 0]]*7 + [[1, 0]]*8 + [[-1, 0]]*8, [[1, 0], [0, 1]]
    # Zero pivots, zero members and negative candidates in unaligned tails.
    yield [[0, 0]]*8 + [[0, -1]]*8 + [[1, 0]]*3, [[0, 1], [-1, 2], [0, 0]]
    rng = random.Random(579)
    for d in (1, 3, 8, 13, 17):
        for exponents in ((-4, 0, 3), (-149, -55, 42, 126)):
            def point():
                return [rng.choice((-1, 0, 1))*2.0**rng.choice(exponents) for _ in range(d)]
            rows = [point() for _ in range(35)]
            rows[3] = rows[16]
            queries = [point() for _ in range(5)] + [rows[3]]
            yield rows, queries
    # Each query has a near-perfect match in exactly one compact group.
    rows = [[(int(i == j) + (r-4)*0.001) for j in range(8)]
            for i in range(8) for r in range(8)]
    yield rows, rows[1::8]


def grouped():
    comparisons = skipped = 0
    for rows, queries in grouped_cases():
        for metric in ("dot", "cosine"):
            for k in (1, 4, 11, len(rows)+1):
                expected = [rank(q, rows, k, metric) for q in queries]
                for layout in ("rows", "packed"):
                    for precision, size in (("auto", 8), ("double", 16)):
                        idx = DenseIndex(rows, metric=metric, backend="native", layout=layout,
                                         precision=precision, block_size=size)
                        got, stats = idx.search_many(queries, k, ids_only=True, with_stats=True)
                        require(got == expected, ("grouped", metric, k, layout, precision,
                                                  size, got, expected))
                        skipped += stats["skipped_rows"]
                        comparisons += len(queries)
    require(skipped > 0, "group bounds did not prune any candidates")
    print(f"Grouped search verified {comparisons} rankings, {skipped} skipped row visits")


def panels():
    # The first panel sets a cutoff. A later panel has a single better
    # candidate whose entire advantage lies below a binary64 ULP.
    total = 0
    for tiny in (2.0**-40, 2.0**-149):
        q = [1.0, tiny]
        for sign in (1, -1):
            # Include negative cutoffs and a partly filled last panel.
            low = [-2.0, 1.0] if sign > 0 else [-1.0, 0.0]
            base = [1.0, 0.0] if sign > 0 else [-1.0, -2*tiny]
            winner = [1.0, tiny] if sign > 0 else [-1.0, 2*tiny]
            rows = [base]+[low]*7 + [low]*8 + [low]*7+[winner]+[low]*3
            for metric in ("dot", "cosine"):
                expected = rank(q, rows, 1, metric)
                require(expected == [23], ("panel fixture", metric, tiny, sign, expected))
                for precision in ("auto", "double"):
                    index = DenseIndex(rows, backend="native", precision=precision)
                    ids, stats = index.search_many([q]*5, 1, metric, ids_only=True, with_stats=True)
                    require(ids == [expected]*5, ("panel", metric, precision, tiny, sign, ids))
                    total += stats["filtered_rows"]
    require(total > 0, "full panels never filtered")
    print(f"Packed cutoff verification passed, {total} scalar heap visits avoided")


def streamed():
    # Cross the constructor chunk boundary and the 16-query batch boundary.
    n, d = 1025, 65
    def rows():
        for i in range(n):
            yield array("f", [i, n-i]+[0.0]*(d-2))
    flat = array("f", chain.from_iterable(rows()))
    base = DenseIndex.from_flat(flat, d, metric="dot", backend="native", layout="rows")
    queries = [[v, 1-v]+[0]*(d-2) for v in range(-9, 10)]
    expected = base.search_many(queries, 3)
    require([x[0] for x in expected[0]] == [0, 1, 2], "first streamed query")
    require([x[0] for x in expected[-1]] == [1024, 1023, 1022], "last streamed query")
    for layout in ("rows", "packed"):
        for block in (0, 64):
            obj = DenseIndex(rows(), backend="native", metric="dot", layout=layout,
                             block_size=block)
            require(obj.search_many(iter(queries), 3) == expected, ("streamed", layout, block))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--python-only", action="store_true", help="never invoke a compiler")
    mode.add_argument("--require-native", action="store_true", help="fail if C11 is unavailable")
    parser.add_argument("--dense-only", action="store_true", help="skip binary, sparse and signed-byte tests")
    args = parser.parse_args()
    native = False
    if not args.python_only:
        lib, issue = _library()
        native = lib is not None
        if issue and args.require_native:
            parser.error(issue)
        if not native:
            print("Native kernels unavailable. Running Python checks only.")
    suite = unittest.defaultTestLoader.loadTestsFromName("audit.test_oracle")
    require(unittest.TextTestRunner().run(suite).wasSuccessful(), "oracle tests")
    targets = [("python", "rows", "auto")]
    contract("python")
    if native:
        contract("native")
        targets.extend(("native", layout, precision) for layout in ("rows", "packed")
                       for precision in ("auto", "double"))
    for backend, layout, precision in targets:
        count, scores, stats = audit(backend, layout, precision)
        print(f"{backend}/{layout}/{precision} passed {count} batch cases in both output modes,"
              f" {scores} displayed scores, {stats}", flush=True)
        if backend == "native":
            count, pruned = check_blocks(layout, precision)
            print(f"  Group boundary audit passed {count} batches and pruned {pruned} row visits")
    if native:
        grouped()
        panels()
        streamed()
    if not args.dense_only:
        subprocess.run([sys.executable, "-B", "binary/check.py"], check=True, cwd=ROOT)
        subprocess.run([sys.executable, "-B", "sparse/check.py"], check=True, cwd=ROOT)
        if native:
            subprocess.run([sys.executable, "-B", "int8/run.py", "--check-only"],
                           check=True, cwd=ROOT)
    print("All requested checks passed.")


if __name__ == "__main__":
    main()
