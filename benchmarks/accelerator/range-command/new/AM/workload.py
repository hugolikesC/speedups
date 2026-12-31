"""Loose counters needed to fill graded counting strips."""

from random import Random


SOURCE = (
    "sum(base + position * extra for level in range(n) "
    "for strip in range(level + 1) for position in range(level + strip + 1))"
)


def generate(seed, n):
    rng = Random(seed)
    return {"n": n, "base": rng.randint(1, 8), "extra": rng.randint(1, 3)}


def direct(params):
    n = params["n"]
    base = params["base"]
    extra = params["extra"]
    return sum(
        base + position * extra
        for level in range(n)
        for strip in range(level + 1)
        for position in range(level + strip + 1)
    )


def specialist(params):
    n = params["n"]
    base = params["base"]
    extra = params["extra"]
    # A strip of length m needs m base sets and m*(m-1)/2 extras.
    # Sum each over the level-strip square plus its diagonal, then halve.
    return n * (n + 1) * (12 * n * base + (n - 1) * (7 * n + 2) * extra) // 24
