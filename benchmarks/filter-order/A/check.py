"""Run with python3 -B check.py. No fixtures, external packages or network."""

from collections import Counter
from itertools import accumulate, permutations, product
from random import Random

import order


class Row:
    __slots__ = ()
    __hash__ = None

    def forbidden(self, *args):
        raise AssertionError("inspected an opaque input")

    __bool__ = __eq__ = __lt__ = __iter__ = __len__ = forbidden


class Test(Row):
    def __init__(self, slot, truth, calls):
        self.slot, self.truth, self.calls = slot, truth, calls

    def __call__(self, row):
        self.calls[id(row), self.slot] += 1
        return bool(self.truth[id(row)] & (1 << self.slot))


def verify(rows, truth, slots, durations):
    original = tuple(rows)
    expected = [r for r in rows if truth[id(r)] == 7]
    calls = Counter()
    predicates = tuple(Test(i, truth, calls) for i in slots)
    clock = order._clock
    try:
        if durations is not None:
            # Drive each pilot branch even on machines with a coarse timer.
            ticks = accumulate((0, *durations, 11, 150, 250, 300))
            order._clock = lambda: next(ticks)
        got = order.run(predicates, rows)
    finally:
        order._clock = clock
    assert type(got) is list and len(got) == len(expected)
    assert all(a is b for a, b in zip(got, expected))
    assert len(rows) == len(original) and all(a is b for a, b in zip(rows, original))

    counts = Counter(map(id, rows))
    assert all(key in counts for key, slot in calls)
    for key, n in counts.items():
        tested = [calls[key, i] for i in range(3)]
        assert max(tested) <= n
        if truth[key] == 7:
            assert tested == [n, n, n]
        else:
            assert sum(tested[i] for i in range(3) if not truth[key] & (1 << i)) >= n


def check_batches():
    rng = Random(31415)
    clocks = (None, (0, 0, 0), (100, 120, 140), (100, 120, 3200),
              (2400, 3000, 100), (400, 360, 275))
    for n in (1, 7, 8, 16, 223, 224, 225, 511, 512, 513, 1535, 1536, 1537,
              1792, 4095, 4096, 4097, 10001):
        rows = [Row() for _ in range(n)]
        masks = [rng.randrange(8) for _ in rows]
        for index, slots in enumerate(permutations(range(3))):
            truth = {id(r): mask for r, mask in zip(rows, masks)}
            verify(rows, truth, slots, clocks[index])
            masks.reverse()

    # Repeated positions may reference exactly the same unhashable object.
    pool = [Row() for _ in range(9)]
    rows = [pool[i] for i in [0, 1, 2, 0, 3, 4, 5, 6, 7, 8, 2] * 170]
    for masks in ([7, 0, 7, 1, 2, 3, 4, 5, 6], *([m] * 9 for m in (7, 6, 5, 3, 0))):
        truth = {id(r): mask for r, mask in zip(pool, masks)}
        for durations in clocks:
            verify(rows, truth, (0, 1, 2), durations)


def check_scores():
    # Independent direct evaluation of all six smoothed expected costs.
    slots = (0, 1, 2)
    orders = tuple(permutations(slots))
    for rows in product(range(8), repeat=3):
        masks = tuple(int.from_bytes(bytes((r >> i) & 1 for r in rows), "little")
                      for i in slots)
        for times in ((0, 0, 0), (1, 1, 1), (1, 10, 3), (11, 0, 4), (8, 9, 7)):
            def cost(ijk):
                i, j, k = ijk
                passed = [r for r in rows if r & (1 << i)]
                both = [r for r in passed if r & (1 << j)]
                return (2 * (len(rows) + 2) * times[i] +
                        2 * (len(passed) + 1) * times[j] + (2 * len(both) + 1) * times[k])

            chosen = order._best(slots, len(rows), masks, times)
            assert chosen in orders and cost(chosen) == min(map(cost, orders))


if __name__ == "__main__":
    check_batches()
    check_scores()
    print("OK — identity, order, call limits, rejection witnesses and 2560 score cases")
