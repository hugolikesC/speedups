"""Scheduled person-metres for a hiking club's progressive training walks."""

from random import Random


SOURCE = "sum(2 * (walkers + joiners * outing) * (first_m + extra_m * leg) for outing in range(n) for leg in range(outing + 1))"


def generate(seed, n):
    bits = Random(seed).getrandbits
    return {
        "n": n,
        "walkers": 6 + bits(3),
        "joiners": bits(2),
        "first_m": 350 + 25 * bits(4),
        "extra_m": 5 * (1 + bits(2)),
    }


def direct(params):
    n = params["n"]
    walkers = params["walkers"]
    joiners = params["joiners"]
    first_m = params["first_m"]
    extra_m = params["extra_m"]
    return sum(2 * (walkers + joiners * outing) * (first_m + extra_m * leg)
               for outing in range(n) for leg in range(outing + 1))


def specialist(params):
    n = params["n"]
    walkers = params["walkers"]
    joiners = params["joiners"]
    first_m = params["first_m"]
    extra_m = params["extra_m"]

    # Outing w contributes (w+1)(2*first_m + extra_m*w)(walkers + joiners*w).
    # Combine the three weighted power sums over a common denominator.
    linear = 2 * first_m * joiners + extra_m * walkers
    quadratic = extra_m * joiners
    tail = 4 * linear + (3 * n - 2) * quadratic
    return n * (n + 1) * (12 * first_m * walkers + (n - 1) * tail) // 12
