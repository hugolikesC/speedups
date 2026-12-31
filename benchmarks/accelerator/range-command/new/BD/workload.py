"""Sum the raw weights in an atlas of diagonal edge masks."""

from random import Random


SOURCE = "sum(edge + ramp * (radius + offset - pixel) for radius in range(n) for offset in range(radius + 1) for pixel in range(radius + offset + 1))"


def generate(seed, n):
    rng = Random(seed)
    return {"n": n, "edge": rng.randint(1, 32), "ramp": rng.randint(1, 8)}


def direct(params):
    n = params["n"]
    edge = params["edge"]
    ramp = params["ramp"]
    return sum(edge + ramp * (radius + offset - pixel)
               for radius in range(n)
               for offset in range(radius + 1)
               for pixel in range(radius + offset + 1))


def specialist(params):
    n = params["n"]
    edge = params["edge"]
    ramp = params["ramp"]
    # Factor out n(n+1) from the pixel count and total inward distance.
    return n * (n + 1) * (12 * n * edge + (n - 1) * (7 * n + 2) * ramp) // 24
