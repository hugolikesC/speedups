"""Differential tests for native static selection, counts, and comparison kernels."""
from __future__ import annotations

import argparse
import copy
import itertools
import pickle
import random
from array import array

from native import temporary_backend

MIN, MAX = -(1 << 63), (1 << 63) - 1


def equal(actual, expected):
    if actual != expected:
        raise AssertionError((actual, expected))


def rejects(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError(("unexpected success", fn, args))


def bounds_cases(backend):
    for data in ([], [MIN], [MAX, MIN, 0], [17, 17]):
        tree = backend.index(data)
        n = len(data)
        equal(tree.kth_many([]), [])
        for query in [(-1, 1, 0), (1, 0, 0), (0, n + 1, 0), (0, n, -1),
                      (0, n, n), (0, 0, 0), (n, n, 0), (MAX, MAX, 0),
                      (MIN, MAX, MAX), (0, MAX, MIN)]:
            rejects(IndexError, tree.kth, *query)
            rejects(IndexError, tree.kth_many, [query])
            for method in ("partition", "histogram", "banked", "blocked"):
                rejects(IndexError, backend.direct, data, [query], method)
        for i, j in [(-1, 0), (0, n + 1), (1, 0), (0, 1 << 120)]:
            rejects(IndexError, tree.count_less, i, j, 0)
            rejects(IndexError, tree.count, i, j, 1, 0)
        rejects(IndexError, tree.median_low, n, n)
        rejects(TypeError, tree.kth_many, [(0.0, n, 0)])
        rejects(TypeError, tree.count, 0, n, 1.5, 2)
        rejects(TypeError, tree.kth_many, array("q", [0, 1, 0]))
        rejects(ValueError, tree.kth_many, [(1, 2)])
        rejects(ValueError, tree.kth_many, [(1, 2, 3, 4)])
        rejects(OverflowError, tree.kth_many, [(0, 1 << 68, 0)])
        rejects(TypeError, pickle.dumps, tree)
        rejects(AttributeError, setattr, tree, "_n", 1)
        rejects(AttributeError, delattr, tree, "_address")
        rejects(TypeError, tree.__init__, backend, [123])
        equal(copy.copy(tree) is tree, True)
        equal(copy.deepcopy(tree) is tree, True)

    for bad in ([1.25], ["2"], array("d", [1.0]), [0] * 4096 + [3.5]):
        rejects(TypeError, backend.index, bad)
    for bad in ([MIN - 1], [MAX + 1], array("Q", [MAX + 1]), [0] * 65536 + [MAX + 1]):
        rejects(OverflowError, backend.index, bad)
    for method in ("histogram", "banked", "blocked"):
        rejects(ValueError, backend.direct, [MIN, MAX], [(0, 1, 0)], method)
    equal(backend.index(bytes([9, 8, 7])).kth(0, 3, 0), 7)
    equal(backend.index(memoryview(array("q", [1, 8, 2]))[::-1]).kth(0, 1, 0), 2)
    tree = backend.index([1, 2])
    rejects(IndexError, tree.kth_many, [(0, 1, 0), (1, 2, 1)])
    equal(tree.kth_many([(1, 2, 0)]), [2])


def differential(backend, data, rows, rng):
    source = array("q", data)
    tree = backend.index(source)
    source[:] = array("q", [999])
    n = len(data)
    distinct = len(set(data))
    equal((len(tree), tree.distinct), (n, distinct))
    levels = (max(0, distinct - 1).bit_length() + 5) // 6
    equal(tree.routing_bytes, levels * (n + 256 * (n // 64 + 2)))
    reference = [sorted(data[i:j])[k] for i, j, k in rows]
    equal(tree.kth_many(rows), reference)
    equal(tree.kth_many(iter(rows)), reference)
    equal(backend.index(iter(data)).kth_many(rows), reference)
    equal(backend.direct(data, rows, "partition"), reference)
    if not data or max(data) - min(data) <= 65535:
        for method in ("histogram", "banked", "blocked"):
            equal(backend.direct(data, rows, method), reference)
    for i, j, k in rows[:6]:
        s = sorted(data[i:j])
        equal(tree.kth(i, j, k), s[k])
        equal(tree.median_low(i, j), s[(j - i - 1) // 2])
    cuts = [MIN - 1, MIN, -1, 0, 1, MAX, MAX + 1]
    if data:
        x = rng.choice(data)
        cuts.extend([x, x + 1])
    intervals = [(0, 0), (n, n), (0, n)]
    intervals += [(i, j) for i, j, _ in rows[:4]]
    for i, j in intervals:
        s = data[i:j]
        for lo in cuts:
            equal(tree.count_less(i, j, lo), sum(x < lo for x in s))
            hi = rng.choice(cuts)
            equal(tree.count(i, j, lo, hi), sum(lo <= x < hi for x in s))


def large_boundary(backend, rng):
    # 64**3 + 1 symbols exercise the fourth level and multi-chunk packing.
    n = 64 ** 3 + 1
    gap = 3_000_000_001
    data = [MIN + gap * x for x in reversed(range(n))]
    tree = backend.index(data)
    data.clear()
    equal((len(tree), tree.distinct), (n, n))
    equal(tree.routing_bytes, 4 * (n + 256 * (n // 64 + 2)))
    rows = [(0, n, 0), (0, n, n - 1)]
    for _ in range(128):
        i = rng.randrange(n)
        j = rng.randrange(i + 1, n + 1)
        rows.append((i, j, rng.randrange(j - i)))
    expected = [MIN + gap * (n - j + k) for i, j, k in rows]
    equal(tree.kth_many(rows), expected)
    for (i, j, k), x in zip(rows, expected):
        equal(tree.count_less(i, j, x), k)
        equal(tree.count(i, j, x, x + 1), 1)
    return len(rows)


def numpy_cases(backend):
    import numpy as np
    a = np.array([MAX, 0, MIN, 7, 7, 19, 2], dtype=np.int64)
    q = np.array([(0, 7, 4), (0, 1, 0), (1, 3, 0)], dtype=np.int64)
    reference = [7, MAX, MIN]
    tree = backend.index(a)
    for values in (a, a.astype(">i8"), a.astype("<i8"), np.repeat(a, 2)[::2]):
        for queries in (q, np.asfortranarray(q), q.astype(">i8"), q.astype("u8"),
                        q.astype("i4"), np.repeat(q, 2, axis=1)[:, ::2]):
            equal(backend.index(values).kth_many(queries), reference)
    equal(backend.index(a[::-1]).kth_many(q[:1]), [7])
    equal(tree.kth_many(q[::-1]), reference[::-1])
    equal(tree.kth_many(q[:0]), [])
    equal(backend.index(a[:0]).distinct, 0)
    a.fill(42)
    equal(tree.kth_many(q), reference)
    equal(backend.index(np.arange(8, dtype="uint32")).kth(0, 8, 5), 5)
    for bad in (np.ma.array(a), a.reshape(1, -1), a.astype(float), np.empty(0, "f8")):
        rejects(TypeError, backend.index, bad)
    for bad in (np.ma.array(q), q[:, :2], q.astype(float), q[0]):
        rejects(TypeError, tree.kth_many, bad)
    rejects(OverflowError, backend.index, np.array([1 << 63], dtype=np.uint64))
    rejects(OverflowError, tree.kth_many, np.array([[0, 1 << 63, 1]], dtype=np.uint64))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--numpy", action="store_true", help="also test installed NumPy")
    args = parser.parse_args()
    rng = random.Random(17331)
    arrays = ranks = 0
    with temporary_backend(compare=True) as backend:
        bounds_cases(backend)
        for n in range(6):
            for data in itertools.product((-1, 0, 2), repeat=n):
                rows = [(i, j, k) for i in range(n) for j in range(i+1, n+1)
                        for k in range(j-i)]
                differential(backend, data, rows, rng)
                arrays += 1
                ranks += len(rows)
        for n in (1, 2, 3, 31, 32, 33, 63, 64, 65, 127, 128, 129, 255,
                  511, 512, 513, 1023, 1024, 1025, 4095, 4096, 4097, 8201):
            for data in (
                [MAX] * n,
                list(range(n)),
                list(range(-1, -n - 1, -1)),
                [MIN + rng.randrange(97) for _ in range(n)],
                [MAX - rng.randrange(513) for _ in range(n)],
                [rng.randint(MIN, MAX) for _ in range(n)],
                [rng.choice([MIN, -1, 0, 1, MAX]) for _ in range(n)],
                [rng.randrange(65536) for _ in range(n)],
                [((i * 131) % n) << 22 for i in range(n)],
            ):
                rows = [(0, n, 0), (0, n, n - 1), (n - 1, n, 0)]
                for _ in range(45):
                    i = rng.randrange(n)
                    j = rng.randrange(i + 1, n + 1)
                    rows.append((i, j, rng.randrange(j - i)))
                differential(backend, data, rows, rng)
                arrays += 1
                ranks += len(rows)
        ranks += large_boundary(backend, rng)
        arrays += 1
        if args.numpy:
            numpy_cases(backend)
    print(f"ok: {arrays} arrays, {ranks} selections, counts and invalid inputs"
          + (", NumPy conversions" if args.numpy else ""))


if __name__ == "__main__":
    main()
