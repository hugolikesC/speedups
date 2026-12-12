"""Differential, algebraic and failure checks. Run directly with Python 3."""
from __future__ import annotations

from itertools import product
from math import copysign
from operator import add
from random import Random

from aggregate import Aggregate, BlockAggregate
from controls import methods
from operations import (AFFINE, MOD, OPERATIONS, SEGMENT, SUM, affine_fold,
                        append_segment, compose, kadane, segment)
from workloads import CASES, fixture, verified_answers


def require(ok, detail=None):
    if not ok:
        raise AssertionError(detail)


def raises(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def algebra():
    # Derive all four fields independently by enumerating intervals.
    for n in range(8):
        for seq in product((-3, 0, 2), repeat=n):
            sums = [[sum(seq[i:j]) for j in range(i, n+1)] for i in range(n+1)]
            expected = (sum(seq), max(sums[0]), max(row[-1] for row in sums),
                        max(map(max, sums)))
            require(kadane(seq) == expected, seq)
            require(Aggregate(seq, append_segment, SEGMENT.identity,
                              project=segment).value == expected, seq)
    require(compose((2, 1), (3, 4)) != compose((3, 4), (2, 1)))
    rng = Random(19027)
    for _ in range(200):
        records = [(rng.choice((0, 1, -5, MOD+3)), rng.randrange(-MOD, MOD))
                   for _ in range(rng.randrange(20))]
        a, b = affine_fold(records)
        require((a, b) == Aggregate(records, compose, AFFINE.identity,
                                    project=AFFINE.project).value)
        for seed in (0, 1, 7, MOD-1):
            x = seed
            for c, d in records:
                x = (x*c+d) % MOD
            require((a*seed+b) % MOD == x, records)
    for op in OPERATIONS:
        if op is AFFINE:
            items = [(0, 1), (9, 8), (4, MOD-1)]
        elif op is SUM:
            items = [2**120, -1, -(2**240)]
        else:
            items = [-7, 10, -2, 3]
        values = [op.specialized(items[i:j]) for i in range(len(items)+1)
                  for j in range(i, len(items)+1)]
        f = op.combine
        for x, y, z in product(values, repeat=3):
            require(f(f(x, y), z) == f(x, f(y, z)))
            require(f(x, op.identity) == f(op.identity, x) == x)


def replay(n, width, prune=True):
    # The aggregate is the raw ordered tuple itself. Any misplaced, dropped
    # or duplicated leaf is observable. Independently count work as well.
    rng = Random(2713+n)
    rows = list(range(n))
    merges = scans = scanned = 0

    def join(left, right):
        nonlocal merges
        merges += 1
        return left + right

    def summarize(block):
        nonlocal scanned, scans
        scans += 1
        scanned += len(block)
        return tuple(block)

    if width:
        store = BlockAggregate(iter(rows), join, (), summarize, width=width, prune=prune)
    else:
        store = Aggregate(iter(rows), join, (), project=lambda x: (x,), prune=prune)
    require(len(store) == n and store.value == tuple(rows))
    require(merges == store.last.merges == max(0, (scans if width else n)-1))
    require(scanned == (n if width else 0))
    seen = set()
    for t in range(48):
        if n == 0 or t % 8 == 0:
            indices = []
        elif t % 8 == 1:
            indices = [n-1, n-1, n-1]
        elif t % 8 == 2:
            indices = list(range(n))
            rng.shuffle(indices)
        elif t % 8 == 3:
            indices = list(range(max(0, n - n//4), n))
        elif t % 8 == 4:
            indices = list(range(0, n, 3))
        else:
            indices = rng.choices(range(n), k=max(1, n//10))
        patch = [(i, rng.randrange(-2*n, 2*n+1)) for i in indices]
        if t % 8 == 7:
            patch.extend((i, rows[i]) for i in indices)
        for i, x in patch:
            rows[i] = x
        merges = scans = scanned = 0
        answer = store.apply(iter(patch) if t % 16 < 8 else patch)
        seen.add(store.last.strategy)
        require(answer == store.value == tuple(rows), (n, width, t))
        require(merges == store.last.merges <= max(0, n-1))
        if width:
            touched = {i//width for i in indices}
            if store.last.strategy == "refresh":
                touched = set(range((n+width-1)//width))
            expect = sum(min(width, n-j*width) for j in touched)
            require(scans == store.last.blocks_scanned == len(touched))
            require(scanned == store.last.records_scanned == expect)
        else:
            require(store.last.distinct_positions == len(set(indices)))
    return seen


def invalid_and_cancelled():
    class BadIndex:
        def __index__(self):
            raise StopIteration

    def interrupted():
        yield 1, 99
        raise ValueError("input interrupted")

    for store in (Aggregate([1, 2], add, 0), BlockAggregate([1, 2], add, 0, sum, width=2)):
        before = store.last
        for exc, updates in ((IndexError, [(0, 5), (-1, 1)]),
                             (IndexError, [(2, 1)]), (TypeError, [(0.5, 2)]),
                             (ValueError, [(0,)]), (ValueError, interrupted()),
                             (RuntimeError, [(BadIndex(), 1)])):
            raises(exc, store.apply, updates)
            require((store.value, store.last) == (3, before))
        require(store.apply([(0, 2), (1, 1)]) == 3)
        require(store.apply([(0, 0)]) == 1)  # unchanged root still commits new leaves
    # A complex batch ending outside the ragged tail must never commit.
    for updates in ([(128, 2), (129, 9)], [(0, 3)]*66 + [(129, 9)]):
        store = BlockAggregate(range(129), add, 0, sum, width=8)
        raises(IndexError, store.apply, updates)
        require(store.value == sum(range(129)))
        require(store.apply([(0, -1)]) == sum(range(129))-1)
    for bad in (0, -1):
        raises(ValueError, lambda: BlockAggregate([], add, 0, sum, width=bad))
    for store in (Aggregate([], add, 0), BlockAggregate([], add, 0, sum)):
        require(store.value == store.apply([]) == 0)
        raises(IndexError, store.apply, [(0, 1)])
    for store in (Aggregate([0.0], add, 0, prune=False),
                  BlockAggregate([0.0], add, 0, lambda b: b[0], prune=False)):
        require(copysign(1, store.apply([(0, -0.0)])) == -1)


def failures():
    def stop(*args):
        raise StopIteration

    raises(RuntimeError, Aggregate, [1, 2], stop, 0)
    raises(RuntimeError, BlockAggregate, [1], add, 0, stop)
    for exc in (ValueError, StopIteration):
        expected = RuntimeError if exc is StopIteration else exc
        # Exercise sparse, aligned-slice, bulk rebuild and fresh dense paths.
        for positions in ([1], range(17, 43), range(0, 129, 3), range(129)):
            for width in (0, 2):
                for target in ("local", "merge"):
                    def maybe_fail(kind, value):
                        nonlocal count
                        if kind == target:
                            count += 1
                            if count == fail_at:
                                raise exc
                        return value

                    def combine(a, b):
                        return maybe_fail("merge", a + b)

                    def build():
                        if width:
                            return BlockAggregate(range(129), combine, 0,
                                                  lambda b: maybe_fail("local", sum(b)),
                                                  width=width)
                        return Aggregate(range(129), combine, 0,
                                         project=lambda x: maybe_fail("local", x))

                    patch = [(i, 500+i) for i in positions]
                    count, fail_at = 0, None
                    reference = build()
                    count = 0
                    answer = reference.apply(patch)
                    calls = count
                    require(calls > 0)
                    for chosen in (1, (calls+1)//2, calls):
                        count, fail_at = 0, None
                        index = build()
                        tree = index._upper if width else index
                        old = [row.copy() for row in tree._levels]
                        last = index.last
                        count, fail_at = 0, chosen
                        raises(expected, index.apply, patch)
                        require(tree._levels == old and index.last == last)
                        if width:
                            require(all(b is None for b in index._pending))
                            require([x for b in index._blocks for x in b] == list(range(129)))
                        fail_at = None
                        require(index.apply(patch) == answer)


def controls():
    passes = 0
    for n in (65, 128, 257):
        for op in OPERATIONS:
            for case in CASES:
                data, batches = fixture(op, case, n, smoke=True)
                expected = verified_answers(op, data, batches)
                if case in ("balanced", "overwrites"):
                    require(len(set(expected)) == 1)
                for name, build in methods(op).items():
                    store = build(data)
                    answers = [store.value] + [store.apply(batch) for batch in batches]
                    require(answers == expected, (n, op.name, case, name))
                    passes += 1
    return passes


if __name__ == "__main__":
    algebra()
    seen = set()
    for n in [*range(18), 31, 32, 33, 63, 64, 65, 127, 128, 129, 257, 1025]:
        for w in (0, 1, 3, 16, 32, 2048):
            for prune in (True, False):
                seen.update(replay(n, w, prune))
    require(seen == {"empty", "unchanged", "sparse", "span", "bulk", "dense", "refresh"}, seen)
    invalid_and_cancelled()
    failures()
    print(f"OK. All seven paths, ordered replay, algebra, rollback and {controls()} control streams.")
