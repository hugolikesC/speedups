#!/usr/bin/env python3
"""Exact checks for weighted.py. Only the small independent oracle enumerates orders."""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations, permutations, product
from random import Random

from weighted import solve


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def finish(p, order):
    result = [0]*len(p)
    work = 0
    for i in order:
        work += p[i]
        result[i] = work
    return tuple(result)


def deadlines(p, family, ascending):
    ids = tuple(range(len(p)))
    orders = [tuple(dict.fromkeys(tuple(order)+ids)) for order in family]
    if ascending:
        orders.append(ids)
    return tuple(map(min, zip(*(finish(p, order) for order in orders))))


@lru_cache(maxsize=4)
def oracle(p):
    # Independent dual bound for each subset, minimizing against every
    # deterministic schedule. No closed-form g(A) or deadline sorting.
    ids = range(len(p))
    finishes = [finish(p, order) for order in permutations(ids)]
    return {h: min(sum(p[i]*c[i] for i in h) for c in finishes)
            for k in range(1, len(p)+1) for h in combinations(ids, k)}


class Tape:
    def __init__(self, *tickets):
        self.tickets = iter(tickets)
        self.ranges = []

    def randrange(self, size):
        self.ranges.append(size)
        t = next(self.tickets)
        require(type(size) is int and 0 <= t < size, "invalid random range")
        return t


def check_draw(plan, support):
    # Integrate the actual sampler over whole cells and all split cells.
    # Probe both ends of a run, then locate any second-draw switch by bisection.
    g = plan.grid
    breaks = {0, g}
    for time in plan.levels[:-1]:
        q = time*g
        i = q.numerator//q.denominator
        breaks.update((i, i+1))
    dist = Counter({plan.base: F(1, 2)})
    for ticket in (0, g-1):
        rng = Tape(ticket)
        require(plan.draw(rng) == plan.base and rng.ranges == [2*g], "forward half")
    limits = sorted(breaks)
    for a, b in zip(limits, limits[1:]):
        rng = Tape(g+a, 0)
        first = plan.draw(rng)
        require(rng.ranges[0] == 2*g, "first draw")
        if len(rng.ranges) == 1:
            require(plan.draw(Tape(g+b-1)) == first, "unaccounted join")
            dist[first] += F(b-a, 2*g)
            continue
        require(b == a+1 and len(rng.ranges) == 2, "unexpected split")
        size = rng.ranges[1]
        last = plan.draw(Tape(g+a, size-1))
        require(first != last, "empty side of split")
        lo, hi = 0, size-1
        while hi-lo > 1:
            mid = (lo+hi)//2
            chosen = plan.draw(Tape(g+a, mid))
            require(chosen in (first, last), "third outcome in cell")
            if chosen == first:
                lo = mid
            else:
                hi = mid
        dist[first] += F(hi, 2*g*size)
        dist[last] += F(size-hi, 2*g*size)
    require(dist == support, "integer sampler distribution")


def small(p, family, ascending=True, sample=False):
    n = len(p)
    plan = solve(iter(p), map(iter, family), include_ascending=ascending)
    d = deadlines(p, family, ascending)
    require(plan.deadlines == d and plan.costs == p, "priority completion")
    oracle_cost = oracle(p)
    bounds = {h: F(v, sum(p[i]*d[i] for i in h)) for h, v in oracle_cost.items()}
    require(plan.ratio == max(bounds.values(), default=F(1)), "dual lower bound")
    if p:
        require(bounds[tuple(sorted(plan.witness))] == plan.ratio, "wrong adversary")
    support = {order: prob for prob, order in plan.support()}
    require(len(support) == len(list(plan.support())) <= max(n, 1), "support count")
    require(sum(support.values()) == 1 and all(v > 0 for v in support.values()), "masses")
    require(all(sorted(order) == list(range(n)) for order in support), "nonpermutation")
    # Integer tickets avoid repeated rational reductions in the hit-set loop.
    total = 2*plan.scale
    weighted = []
    start = 0
    for order, prob in support.items():
        mass = prob*total
        require(mass.denominator == 1, "ticket precision")
        stop = start+int(mass)
        require(plan.order_for_ticket(start) == plan.order_for_ticket(stop-1) == order,
                "ticket endpoints")
        weighted.append((int(mass), finish(p, order)))
        start = stop
    means = tuple(F(sum(a*c[i] for a, c in weighted), total) for i in range(n))
    require(means == plan.expected, "completion expectation")
    for h in oracle_cost:
        work = sum(a*min(c[i] for i in h) for a, c in weighted)
        require(F(work, total*min(d[i] for i in h)) <= plan.ratio, "multi-hit failure")
    require(plan.search(lambda _: False, Tape(0)) == (None, sum(p)), "miss")
    if sample:
        check_draw(plan, support)
        for k in range(n):
            seen = []
            def test(i):
                seen.append(i)
                return i == k
            result = plan.search(test, Tape(plan.grid, 0))
            order = plan.draw(Tape(plan.grid, 0))
            require(seen == list(order[:order.index(k)+1])
                    and result == (k, sum(p[i] for i in seen)), "search trace")


def crossing(weights, times):
    # For each endpoint, sum the weight to its left multiplied by
    # (1 - maximum intervening join time). Stack groups equal maxima.
    stack = []
    contributions = [F(0)]
    for w, t in zip(weights, times):
        total = contributions[-1]
        while stack and stack[-1][0] <= t:
            z, size = stack.pop()
            total -= size*(1-z)
            w += size
        stack.append((t, w))
        contributions.append(total+w*(1-t))
    return contributions


def large(p, family):
    plan = solve(p, family)
    weights = [p[i] for i in plan.base]
    joins = [plan.levels[j-1] for j in plan.cut]
    require(max(t.denominator for t in plan.levels) <= sum(p)**6, "event bit bound")
    require(plan.deadlines == deadlines(p, family, True), "large priority completion")
    left = crossing(weights, joins)
    right = crossing(weights[::-1], joins[::-1])[::-1]
    baseline = finish(p, plan.base)
    for j, i in enumerate(plan.base):
        require(baseline[i]+(right[j]-left[j])/2 == plan.expected[i], "pair expectation")
        require(plan.expected[i] <= plan.ratio*plan.deadlines[i], "large cap")
    work = sum(p[i] for i in plan.witness)
    cost = (work**2+sum(p[i]**2 for i in plan.witness))//2
    require(plan.ratio == F(cost, sum(p[i]*plan.deadlines[i] for i in plan.witness)),
            "large witness")
    require(sorted(plan.draw(Random(819))) == list(range(len(p))), "large draw")


def invalid():
    for p, family in [([0], []), ([1.5], []), ([True], []), ([-2], []),
                      ([1], [[-1]]), ([1], [[1]]), ([1], [[False]]), ([], [[0]])]:
        try:
            solve(p, family)
        except ValueError:
            continue
        raise AssertionError("bad input accepted")
    try:
        solve([1], [], include_ascending=False)
    except ValueError:
        pass
    else:
        raise AssertionError("missing order")
    plan = solve([2, 3], [[1]])
    for bad in (-1, True, 0.0, 2*plan.scale):
        try:
            plan.order_for_ticket(bad)
        except ValueError:
            continue
        raise AssertionError("bad ticket")


def main():
    invalid()
    counts = Counter()
    def check(p, *args, **kwargs):
        small(p, *args, **kwargs)
        counts[len(p)] += 1
    check((), (), sample=True)
    for n in (1, 2, 3):
        orders = list(permutations(range(n)))
        for p in product((1, 2, 3), repeat=n):
            for size in range(1, len(orders)+1):
                for family in combinations(orders, size):
                    check(p, family, False, size == len(orders))
    for p in product((1, 2, 3), repeat=4):
        for order in permutations(range(4)):
            check(p, (order,))
    rng = Random(720539)
    for n in (5, 6):
        for j in range(36):
            p = tuple(rng.randrange(1, 37) for _ in range(n))
            family = [rng.choices(range(n), k=rng.randrange(2*n+1))
                      for _ in range(rng.randrange(1, 8))]
            check(p, family, bool(j % 2), True)
        check((1,)*n, tuple((i,) for i in range(n)), sample=True)
    check((3, 1, 4, 2), ((1, 3, 0), (2, 0, 3)), sample=True)
    check((2**190, 7, 11, 2**151-1, 2**199, 1), ((5, 4), (3, 1, 2)), sample=True)
    for n in (7, 41, 128, 512, 4096):
        large([rng.randrange(1, 3000) for _ in range(n)],
              [rng.sample(range(n), n) for _ in range(5)])
    print("PASS", sum(counts.values()), "exact small games", dict(counts),
          "and five larger certificates")


if __name__ == "__main__":
    main()
