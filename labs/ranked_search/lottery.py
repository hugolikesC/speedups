"""Optimal expected work for fixed hits on distinct, equal-cost blocks.

See BOUNDS.md for the deadline calculation and the randomized construction.
An independent uniform randrange is required for the expected guarantee.
"""
from fractions import Fraction
from itertools import islice
from math import gcd


def expected_bound(plan):
    """Return the optimal expected factor and number of prefix slots to mix.

    Computed using sparse events only, even on enormous virtual domains.
    """
    if not plan._due:
        return Fraction(1), 0
    changes = {1: 0, plan.n + 1: 0}
    for block, rank in plan._due.items():
        changes[rank] = changes.get(rank, 0) + 1
        changes[block + 1] = changes.get(block + 1, 0) - 1

    # Between events t, the prefix contains t+c IDs with rank sum
    # t(t+1)/2 + offset. Check the maximum within each integer gap.
    events = sorted(changes)
    c = offset = 0
    num = den = 1
    for start, stop in zip(events, events[1:]):
        c += changes[start]
        offset += start * changes[start]
        t = min(stop - 1, max(start, 2 * offset // c)) if c else start
        a = (t + c) * (t + c + 1)
        b = t * (t + 1) + 2 * offset
        if a * den > num * b:
            num, den = a, b

    # After the last prefix violating t+c <= factor*t, fixed positions
    # already meet the expected guarantee. Those blocks need no mixing.
    c = last = 0
    for start, stop in zip(events, events[1:]):
        c += changes[start]
        if c:
            t = min(stop - 1, (c * den - 1) // (num - den))
            if t >= start:
                last = t + c
    return Fraction(num, den), last


def _mix(plan, factor, m):
    """Compile a random permutation as independent integer-probability swaps."""
    if not m:
        return (), ()
    ids = tuple(islice(plan.blocks(), m))
    p, q = factor.numerator, factor.denominator
    caps = [p * plan._due.get(i, i + 1) for i in ids]
    # Cap desired mean positions at a common level so they sum to m(m+1)/2.
    remaining = q * (m * (m + 1) // 2)
    for j, cap in enumerate(caps):
        count = m - j
        if cap * count >= remaining:
            break
        remaining -= cap
    scale = q * count
    low = []
    high = [(scale * (i + 1), i) for i in range(m - 1, -1, -1)]
    base = [None] * m
    swaps = []
    for block, cap in zip(ids, caps):
        mean = min(cap * count, remaining)
        while high and high[-1][0] <= mean:
            low.append(high.pop())
        a, i = low.pop()
        base[i] = block
        if a == mean:
            continue
        b, j = high.pop()
        g = gcd(mean - a, b - a)
        swaps.append((i, j, (mean - a) // g, (b - a) // g))
        other = a + b - mean
        (low if other <= mean else high).append((other, j))
    # A swap of the two available slots transfers all future assignments
    # between them. Apply it after the later choices have been resolved.
    swaps.reverse()
    return tuple(base), tuple(swaps)


class Lottery:
    """Reusable random plan. Each query draws a new prefix permutation.

    The guarantee is in expectation for a fixed match set. A particular
    realization can exceed factor. Use expected_bound(plan) to check prefix
    size first. When the factor is below two, generate tail ranges lazily.
    """

    __slots__ = ("factor", "_base", "_swaps", "_plan", "_prepared")

    def __init__(self, plan):
        self.factor, m = expected_bound(plan)
        self._base, self._swaps = _mix(plan, self.factor, m)
        self._plan = plan
        self._prepared = (tuple(plan._batches(self.factor, skip=m))
                          if self.factor >= 2 else None)

    def tail(self):
        """Iterate over the fixed batches after the randomized prefix."""
        if self._prepared is not None:
            return iter(self._prepared)
        return self._plan._batches(self.factor, skip=len(self._base))

    def ranges(self, rng):
        ids = list(self._base)
        for a, b, take, total in self._swaps:
            if rng.randrange(total) < take:
                ids[a], ids[b] = ids[b], ids[a]
        for block in ids:
            yield block, block + 1
        yield from self.tail()

    def search(self, test, rng):
        for lo, hi in self.ranges(rng):
            if test(lo, hi):
                return True
        return False
