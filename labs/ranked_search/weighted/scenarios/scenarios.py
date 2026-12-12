"""Minimax fixed search over the convex hull of shared cost scenarios."""

from dataclasses import dataclass
from fractions import Fraction
from heapq import heapify, heappop, heappush


@dataclass(frozen=True)
class Optimal:
    ratio: Fraction
    order: tuple[int, ...]
    witness: tuple[int, ...]  # A prefix forcing the optimal ratio.


@dataclass(frozen=True)
class Infeasible:
    witness: tuple[int, ...]  # No job can finish last among these jobs.


def _order(values, n):
    order = tuple(values)
    if len(order) != n:
        raise ValueError("Supply complete permutations")
    seen = bytearray(n)
    for i in order:
        if type(i) is not int or not 0 <= i < n or seen[i]:
            raise ValueError("Each order must permute range(len(vectors[0]))")
        seen[i] = 1
    return order


def _data(vectors, orders):
    costs = tuple(tuple(v) for v in vectors)
    if not costs:
        raise ValueError("Supply at least one cost vector")
    n = len(costs[0])
    for v in costs:
        if len(v) != n or any(type(x) not in (int, Fraction) or x <= 0 for x in v):
            raise ValueError("Use equal-length vectors of positive int or Fraction costs")
    rivals = tuple(_order(o, n) for o in orders)
    if not rivals:
        raise ValueError("Supply at least one rival order")
    return costs, rivals


def _caps(caps, k):
    if caps is None:
        return (None,)*k
    caps = tuple(caps)
    if len(caps) != k:
        raise ValueError("Supply one cap per rival")
    if any(c is not None and (type(c) not in (int, Fraction) or c < 1) for c in caps):
        raise ValueError("Use caps >= 1 of type int or Fraction, or None")
    return caps


def evaluate(vectors, orders, order):
    """Return the exact worst factor of the fixed order against each rival."""
    costs, rivals = _data(vectors, orders)
    n = len(costs[0])
    order = _order(order, n)
    factors = [Fraction(1)]*len(rivals)
    for v in costs:
        t = 0
        done = [0]*n
        for i in order:
            t += v[i]
            done[i] = t
        for r, rival in enumerate(rivals):
            num, den = factors[r].as_integer_ratio()
            due = 0
            for i in rival:
                due += v[i]
                if done[i]*den > due*num:
                    num, den = done[i], due
            factors[r] = Fraction(num, den)
    return tuple(factors)


def solve(vectors, orders, caps=None):
    """Find one order minimizing worst work against the cheapest rival.

    One common vector from the convex hull applies to every order on each
    lookup. Supply complete orders and optional per-order factors (None for
    an unprotected rival). Use exact int or Fraction inputs throughout.
    Return Optimal(ratio, order, witness) or Infeasible(witness).
    """
    costs, rivals = _data(vectors, orders)
    n, k = len(costs[0]), len(rivals)
    bounds = _caps(caps, k)
    remaining = [sum(v) for v in costs]
    prefix = [remaining.copy() for _ in rivals]
    need = [k]*n
    end = [n]*k
    ratio, critical = Fraction(1), n
    reverse = []

    def frontier(r):
        if not end[r]:
            return None
        # All scenarios share the same rival ranking. Release a job once
        # for this rival, at the largest of the scenario thresholds.
        num = den = 1
        for t, f in zip(remaining, prefix[r]):
            if t*den > f*num:
                num, den = t, f
        cap = bounds[r]
        if cap is not None and num > cap*den:
            return None
        return Fraction(num, den), r

    for size in range(n, 0, -1):
        heap = [e for r in range(k) if (e := frontier(r)) is not None]
        heapify(heap)
        while heap:
            value, r = heappop(heap)
            if value > ratio:
                ratio, critical = value, size
            end[r] -= 1
            i = rivals[r][end[r]]
            for s, v in enumerate(costs):
                prefix[r][s] -= v[i]
            need[i] -= 1
            if not need[i]:
                reverse.append(i)
                for s, v in enumerate(costs):
                    remaining[s] -= v[i]
                break
            event = frontier(r)
            if event is not None:
                heappush(heap, event)
        else:
            return Infeasible(tuple(i for i, count in enumerate(need) if count))

    order = tuple(reversed(reverse))
    return Optimal(ratio, order, order[:critical])
