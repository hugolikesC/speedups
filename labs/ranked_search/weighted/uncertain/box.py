"""Exact fixed-order minimax search with independent intervals of costs."""

from dataclasses import dataclass
from fractions import Fraction
from heapq import heapify, heappop, heappush


@dataclass(frozen=True)
class Optimal:
    ratio: Fraction
    order: tuple[int, ...]
    witness: tuple[int, ...]  # A prefix giving the matching lower bound.


@dataclass(frozen=True)
class Infeasible:
    witness: tuple[int, ...]  # No job can be last among these jobs.


def _order(values, n):
    order = tuple(values)
    seen = bytearray(n)
    if len(order) != n:
        raise ValueError("Orders must be complete")
    for i in order:
        if type(i) is not int or not 0 <= i < n or seen[i]:
            raise ValueError("Each order must permute range(len(lo))")
        seen[i] = 1
    return order


def _data(lo, hi, orders):
    lo, hi = tuple(lo), tuple(hi)
    for a, b in zip(lo, hi, strict=True):
        if type(a) not in (int, Fraction) or type(b) not in (int, Fraction) or not 0 < a <= b:
            raise ValueError("Use int or Fraction bounds satisfying 0 < lo <= hi")
    rivals = tuple(_order(o, len(lo)) for o in orders)
    if not rivals:
        raise ValueError("Supply at least one rival order")
    return lo, hi, rivals


def _caps(caps, k):
    if caps is None:
        return (None,)*k
    caps = tuple(caps)
    if len(caps) != k:
        raise ValueError("Supply one cap per rival order")
    for cap in caps:
        if cap is not None and (type(cap) not in (int, Fraction) or cap < 1):
            raise ValueError("Use caps >= 1 of type int or Fraction, or None")
    return caps


def evaluate(lo, hi, orders, order):
    """Return this order's exact worst factor against each rival, in input order."""
    lo, hi, rivals = _data(lo, hi, orders)
    done = [0]*len(lo)
    t = 0
    for i in _order(order, len(lo)):
        t += hi[i]
        done[i] = t
    factors = []
    for rival in rivals:
        a = b = 0
        excess = Fraction()
        for i in rival:
            a += lo[i]
            b += hi[i]
            excess = max(excess, Fraction(done[i]-b, a))
        factors.append(1+excess)
    return tuple(factors)


def solve(lo, hi, orders, caps=None):
    """Minimize the worst ratio versus the cheapest supplied order.

    Supply complete permutations, positive interval endpoints and optional
    per-order caps (None means unprotected). All numbers must be int or
    Fraction. Every rival participates in the comparison. Each query has
    one common cost vector. The answer is an Optimal or Infeasible.
    """
    lo, hi, rivals = _data(lo, hi, orders)
    n, k = len(lo), len(rivals)
    bounds = _caps(caps, k)

    # Each order releases jobs from its end. Only a job released by all
    # orders can be picked, so all unreleased prefixes are still live.
    need = [k]*n
    end = [n]*k
    remaining = sum(hi)
    low = [sum(lo)]*k
    high = [remaining]*k
    reverse = []
    ratio, critical = Fraction(1), n

    def frontier(r):
        if not end[r]:
            return None
        required = 1 + Fraction(remaining-high[r], low[r])
        if bounds[r] is not None and required > bounds[r]:
            return None
        return required, r

    for size in range(n, 0, -1):
        # Only removals change the total. Rebuild in O(k) after each one.
        heap = [event for r in range(k) if (event := frontier(r)) is not None]
        heapify(heap)
        while heap:
            value, r = heappop(heap)
            if value > ratio:
                ratio, critical = value, size
            end[r] -= 1
            i = rivals[r][end[r]]
            low[r] -= lo[i]
            high[r] -= hi[i]
            need[i] -= 1
            if not need[i]:
                reverse.append(i)
                remaining -= hi[i]
                break
            event = frontier(r)
            if event is not None:
                heappush(heap, event)
        else:
            return Infeasible(tuple(i for i, count in enumerate(need) if count))

    order = tuple(reversed(reverse))
    return Optimal(ratio, order, order[:critical])
