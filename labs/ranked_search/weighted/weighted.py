"""Exact minimax lotteries for search with known positive integer block costs."""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from functools import cached_property
from fractions import Fraction
from heapq import heapify, heappop, heappush
from itertools import accumulate
from math import lcm
import random


@dataclass(frozen=True)
class Lottery:
    """A compact lottery. Costs, deadlines and expected completions use block IDs.

    Boundary j joins adjacent positions j and j+1 at the time given
    by levels[cut[j]-1]. Level one in time is a never-join sentinel.
    """
    costs: tuple[int, ...]
    deadlines: tuple[int, ...]
    ratio: Fraction
    witness: tuple[int, ...]
    expected: tuple[Fraction, ...]
    base: tuple[int, ...]
    levels: tuple[Fraction, ...]
    cut: tuple[int, ...]
    grid: int

    def _order(self, passed):
        if passed == 0:
            return self.base
        result = []
        start = 0
        for end, rank in enumerate(self.cut, 1):
            if passed < rank:
                result.extend(reversed(self.base[start:end]))
                start = end
        result.extend(reversed(self.base[start:]))
        return tuple(result)

    @cached_property
    def scale(self):
        """Optional common denominator. Can be large. Unused by draw()."""
        return lcm(*(t.denominator for t in self.levels))

    def order_for_ticket(self, ticket):
        """Decode one integer ticket in range(2*scale)."""
        if type(ticket) is not int or not 0 <= ticket < 2*self.scale:
            raise ValueError("ticket outside range(2*scale)")
        if ticket < self.scale:
            return self.base
        u = Fraction(ticket-self.scale, self.scale)
        return self._order(bisect_right(self.levels, u))

    def draw(self, rng=random):
        """Sample one permutation using at most two uniform integer draws."""
        ticket = rng.randrange(2*self.grid)
        if ticket < self.grid:
            return self.base
        cell = ticket-self.grid
        passed = bisect_right(self.levels, Fraction(cell, self.grid))
        t = self.levels[passed]  # strictly after the left cell endpoint
        # At most one join time lies strictly inside this cell. Split the
        # cell at that exact rational fraction of its width, when needed.
        part = t.numerator*self.grid - cell*t.denominator
        if part < t.denominator and rng.randrange(t.denominator) >= part:
            passed += 1
        return self._order(passed)

    def support(self):
        """Yield distinct (probability, permutation) pairs without scanning tickets."""
        yield (1+self.levels[0])/2, self.base
        for rank, (a, b) in enumerate(zip(self.levels, self.levels[1:]), 1):
            yield (b-a)/2, self._order(rank)

    def search(self, test, rng=random):
        """Return (first matching block or None, total charged work)."""
        charged = 0
        for i in self.draw(rng):
            charged += self.costs[i]
            if test(i):
                return i, charged
        return None, charged


def _deadlines(p, priorities, include_ascending):
    n = len(p)
    d = list(accumulate(p)) if include_ascending else [sum(p)+1]*n
    have_order = include_ascending
    seen = [0]*n
    for epoch, order in enumerate(priorities, 1):
        have_order = True
        work = 0
        for i in order:
            if type(i) is not int or not 0 <= i < n:
                raise ValueError("priority IDs must be integers in range(len(costs))")
            if seen[i] != epoch:
                seen[i] = epoch
                work += p[i]
                d[i] = min(d[i], work)
        # Omitted IDs cannot improve on ascending when that order is present.
        if not include_ascending:
            for i in range(n):
                if seen[i] != epoch:
                    work += p[i]
                    d[i] = min(d[i], work)
    if n and not have_order:
        raise ValueError("a nonempty universe needs at least one solo order")
    return tuple(d)


def _bound(p, d):
    ids = sorted(range(len(p)), key=d.__getitem__)
    work = numerator = denominator = best = last = 0
    divisor = 1
    for j, i in enumerate(ids, 1):
        work += p[i]
        numerator += p[i]*work
        denominator += p[i]*d[i]
        if numerator*divisor >= best*denominator:
            best, divisor, last = numerator, denominator, j
    return Fraction(best, divisor), tuple(ids[:last])


def _targets(p, d, ratio):
    # y = 2*E[completion] - cost. Clip scaled caps at a common ceiling.
    q = ratio.denominator
    caps = [2*ratio.numerator*t-q*w for w, t in zip(p, d)]
    base = tuple(sorted(range(len(p)), key=caps.__getitem__))
    remaining = sum(p)
    area = q*remaining**2
    for i in base:
        if caps[i]*remaining >= area:
            ceiling = Fraction(area, q*remaining)
            y = tuple(min(Fraction(x, q), ceiling) for x in caps)
            return base, y
        area -= p[i]*caps[i]
        remaining -= p[i]
    raise ArithmeticError("insufficient area under completion caps")


def _merge_times(widths, y):
    # Time is cumulative mixture mass. Boundary j disappears when its
    # nonnegative residual gap falls to zero. Only neighboring speeds change.
    n = len(widths)
    prefix = list(accumulate(widths, initial=0))
    left = [j-1 for j in range(n-1)]
    right = [j+1 for j in range(n-1)]
    area = list(accumulate((w*v for w, v in zip(widths, y)), initial=Fraction()))

    def meeting(j):
        a, mid, b = left[j]+1, j+1, right[j]+1
        first = (area[mid]-area[a]) / (prefix[mid]-prefix[a])
        second = (area[b]-area[mid]) / (prefix[b]-prefix[mid])
        return (second-first) / (prefix[b]-prefix[a])

    due = [meeting(j) for j in range(n-1)]
    queue = [(t, j) for j, t in enumerate(due)]
    heapify(queue)
    joins = [Fraction(1)]*(n-1)
    while queue:
        t, j = heappop(queue)
        if t != due[j]:
            continue
        if t >= 1:
            break
        joins[j] = t
        due[j] = None
        a, b = left[j], right[j]
        if a >= 0:
            right[a] = b
        if b < n-1:
            left[b] = a
        for k in (a, b):
            if 0 <= k < n-1:
                updated = meeting(k)
                if updated < t:
                    raise ArithmeticError("a boundary moved into the past")
                if updated != due[k]:
                    due[k] = updated
                    heappush(queue, (updated, k))
    if any(t is not None and t != 1 for t in due):
        raise ArithmeticError("residual gap at end of mixture")
    return joins


def solve(costs, priorities=(), *, include_ascending=True):
    """Return an exact Lottery. Position IDs start at zero.

    Each supplied priority keeps first mentions and appends missing IDs
    in ascending order. By default the ascending order also competes.
    Set include_ascending=False for precisely the supplied family.
    """
    p = tuple(costs)
    if any(type(w) is not int or w <= 0 for w in p):
        raise ValueError("costs must be positive integers")
    if type(include_ascending) is not bool:
        raise TypeError("include_ascending must be a bool")
    d = _deadlines(p, priorities, include_ascending)
    if not p:
        return Lottery((), (), Fraction(1), (), (), (), (Fraction(1),), (), 1)
    ratio, witness = _bound(p, d)
    base, y = _targets(p, d, ratio)
    return _assemble(p, d, ratio, witness, base, y)


def _assemble(p, d, ratio, witness, base, y):
    """Turn feasible doubled midpoint targets into a compact lottery."""
    means = tuple((a+w)/2 for a, w in zip(y, p))
    times = _merge_times([p[i] for i in base], [y[i] for i in base])
    levels, cut = [], [0]*len(times)
    for j in sorted(range(len(times)), key=times.__getitem__):
        if not levels or times[j] != levels[-1]:
            levels.append(times[j])
        cut[j] = len(levels)
    if not levels or levels[-1] != 1:
        levels.append(Fraction(1))
    grid = max(t.denominator for t in levels)**2
    return Lottery(p, d, ratio, witness, means, base, tuple(levels), tuple(cut), grid)


if __name__ == "__main__":
    plan = solve([3, 1, 4, 2], [[1, 3, 0], [2, 0, 3]])
    print("Earliest solo completions", plan.deadlines)
    print("Exact expected factor", plan.ratio)
    print("Expected completions", *plan.expected)
    for probability, order in plan.support():
        print(probability, order)
