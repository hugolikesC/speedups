"""Horizontal travel for a paper cutter making centered weaving slits."""

from random import Random


SOURCE = (
    "sum(0 if quad*x*x + linear*x + short_c > 0 else "
    "2*(origin + drift*x + (4*unit if quad*x*x + linear*x + long_c <= 0 else 3*unit)) "
    "for x in range(n))"
)


def generate(seed, n):
    rng = Random(seed)
    # The allowed oval has half-height 5k rows and half-width 5u.
    k = max(1, n * rng.randint(6, 9) // 100)
    center = n * rng.randint(46, 54) // 100
    unit = rng.randint(400, 1150)
    return {
        "n": n,
        "origin": 5 * unit + rng.randint(500, 2500),
        "drift": rng.randint(1, 4),
        "unit": unit,
        "quad": 1,
        "linear": -2 * center,
        "short_c": center * center - 16 * k * k,
        "long_c": center * center - 9 * k * k,
    }


def direct(params):
    n = params["n"]
    origin = params["origin"]
    drift = params["drift"]
    unit = params["unit"]
    quad = params["quad"]
    linear = params["linear"]
    short_c = params["short_c"]
    long_c = params["long_c"]
    return sum(0 if quad*x*x + linear*x + short_c > 0 else 2*(origin + drift*x + (4*unit if quad*x*x + linear*x + long_c <= 0 else 3*unit)) for x in range(n))
