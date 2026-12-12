"""Differential and independent exact checks for the integer lottery planner."""
from __future__ import annotations

from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import permutations, product
from random import Random

import fast
import guarded
import planners
import weighted
from integer_factor import _feasible, expected_integer, protect_compact
from integer_lottery import from_scaled, protect_integer, protect_jump_integer, solve_integer


def require(ok, context):
    if not ok:
        raise AssertionError(context)


def check_family(p, orders, cap):
    old = guarded.protect(p, orders, cap)
    binary = planners.protect_fast(p, orders, cap)
    require(protect_jump_integer(iter(p), map(iter, orders), cap) == old, ("jump", p, orders, cap))
    require(protect_integer(iter(p), map(iter, orders), cap) == binary, ("integer", p, orders, cap))
    require(protect_compact(iter(p), map(iter, orders), cap) == binary, ("compact", p, orders, cap))
    require(all(type(v) is F for v in binary.lottery.expected + binary.lottery.levels), "fractions")


def exhaustive():
    count = 0
    for n in range(4):
        perms = list(permutations(range(n)))
        for p in product((1, 2), repeat=n):
            for favorite in perms:
                others = [o for o in perms if o != favorite]
                for flags in product((False, True), repeat=len(others)):
                    orders = (favorite, *(o for flag, o in zip(flags, others) if flag))
                    for cap in (1, F(11, 10), 2):
                        check_family(p, orders, cap)
                        count += 1
                    require(solve_integer(p, orders, include_ascending=False) ==
                            weighted.solve(p, orders, include_ascending=False), "unguarded")
    return count


def check_chords(plan):
    # Independent O(n^3) geometric oracle for the exact disappearance of
    # each boundary. Test every chord lying across that one boundary.
    widths, area = [0], [F(0)]
    for i in plan.base:
        p = plan.costs[i]
        widths.append(widths[-1] + p)
        area.append(area[-1] + p*(2*plan.expected[i]-p))
    require(area[-1] == widths[-1]**2, "wrong total weighted area")
    times = []
    for j in range(1, len(widths)-1):
        candidates = []
        for a in range(j):
            left = (area[j]-area[a]) / (widths[j]-widths[a])
            for b in range(j+1, len(widths)):
                right = (area[b]-area[j]) / (widths[b]-widths[j])
                candidates.append((right-left) / (widths[b]-widths[a]))
        t = min(candidates)
        require(0 <= t <= 1, "invalid event time")
        require(t == plan.levels[plan.cut[j-1]-1], "incorrect chord time")
        times.append(t)
    require(tuple(sorted(set(times + [F(1)]))) == plan.levels, "spurious level")
    expected = [F(0)]*len(plan.costs)
    mass = F(0)
    for weight, order in plan.support():
        require(weight > 0 and sorted(order) == list(range(len(plan.costs))), "support")
        mass += weight
        elapsed = 0
        for i in order:
            elapsed += plan.costs[i]
            expected[i] += weight*elapsed
    require(mass == 1 and tuple(expected) == plan.expected, "reconstructed means")


def check_scaled(p, limits, q):
    # Feasibility comes from known order mixtures, not a search solver.
    d = tuple(limits)
    ratio = F(1, q)
    base, y = weighted._targets(p, d, ratio)
    original = weighted._assemble(p, d, ratio, (), base, y)
    actual = from_scaled(p, d, ratio, (), limits, q)
    require(original == actual, ("scaled", p, limits, q))
    require(all(type(t) is F for t in actual.levels + actual.expected), "fraction output")
    check_chords(actual)
    return actual


def scaled_inputs(rng):
    for n in range(1, 9):
        # All equal heights, all meeting at exactly one, and huge tied costs.
        p = (1,)*n
        check_scaled(p, [n]*n, 1)
        check_scaled(p, list(range(1, n+1)), 1)
        for j in range(32):
            p = tuple(rng.randrange(1, (1 << (1 + (j % 8)**3))+1) for _ in range(n))
            limits = [0]*n
            q = 0
            for _ in range(1+j % 5):
                weight = rng.randrange(1, 1 << (1+j % 11))
                q += weight
                elapsed = 0
                for i in rng.sample(range(n), n):
                    elapsed += p[i]
                    limits[i] += weight*elapsed
            if j % 3:
                limits[rng.randrange(n)] += max(p)*q  # a clipped suffix
            check_scaled(p, limits, q)
    # Distinct nearby events indistinguishable at binary64 resolution.
    d = 1 << 220
    result = check_scaled((1, 1, 1, 1), [7*d, 9*d+2, 11*d-2, 13*d], 4*d)
    narrow = [t for t in result.levels if 0 < t < 1]
    require(len(narrow) >= 2 and len(set(map(float, narrow))) == 1, "near-tie test")


def random_families(rng):
    for n in (1, 2, 3, 7, 13, 31, 64, 127):
        for j in range(15):
            bound = 1 << (1 + (j % 6)**3)
            p = tuple(rng.randrange(1, bound+1) for _ in range(n))
            orders = tuple(tuple(rng.sample(range(n), n)) for _ in range(1 + j % 7))
            cap = 1 + F(rng.randrange(bound), bound)
            check_family(p, orders, cap)
            weights, fav, f, best, cap = guarded._data(p, orders, cap)
            args = (weights, fav, f, tuple(sorted(range(n), key=best.__getitem__)), best, cap)
            require(fast.expected(*args) == expected_integer(*args), "factor metadata")
            if n <= 31:
                shift = 2*max(best).bit_length()
                keys = [(x << shift)//y for x, y in zip(f, best)]
                for i in range(n):
                    probe = (*args[:5], cap.numerator, cap.denominator, f[i], best[i])
                    require(_feasible(*probe, keys, keys[i]) == fast._feasible(*probe),
                            "breakpoint feasibility")
            priorities = [rng.choices(range(n), k=rng.randrange(2*n+1)) for _ in orders]
            for include in (False, True):
                require(solve_integer(iter(p), map(iter, priorities), include_ascending=include)
                        == weighted.solve(p, priorities, include_ascending=include), "partial orders")


def invalid():
    for args in (([], []), ([1], [[]]), ([True], [[0]]), ([1], [[True]]),
                 ([2, 3], [[0, 0]]), ([1], [[0]], 0), ([1], [[0]], 1.0)):
        for fn in (protect_compact, protect_jump_integer, protect_integer):
            try:
                fn(*args)
            except ValueError:
                continue
            raise AssertionError((fn, args))
    for args in (([0],), ([1.0],), ([1], [[-1]]), ([1], [[True]])):
        try:
            solve_integer(*args)
        except ValueError:
            continue
        raise AssertionError(args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--quick", action="store_true", help="skip exhaustive guarded enumeration")
    args = cli.parse_args()
    rng = Random(80919)
    invalid()
    scaled_inputs(rng)
    random_families(rng)
    if not args.quick:
        print("Exhaustive guarded comparisons", exhaustive())
    print("OK. Integer planners, partial priorities, arbitrary feasible caps and chord oracle.")
