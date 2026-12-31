"""Score stitch alignment between two triangular knitted panels."""

from random import Random


SOURCE = "sum((offset + drift * row + gap * (stitch - row)) * (offset + drift * row + gap * (stitch - row)) for row in range(n) for stitch in range(2 * row + 1))"


def generate(seed, n):
    rng = Random(seed)
    return {
        "n": n,
        "offset": rng.randrange(-1200, 1201, 25),
        "drift": rng.randrange(-24, 25, 2),
        "gap": rng.randrange(-120, 121, 5),
    }


def direct(params):
    n = params["n"]
    offset = params["offset"]
    drift = params["drift"]
    gap = params["gap"]
    return sum(
        (offset + drift * row + gap * (stitch - row))
        * (offset + drift * row + gap * (stitch - row))
        for row in range(n)
        for stitch in range(2 * row + 1)
    )


def specialist(params):
    n = params["n"]
    offset = params["offset"]
    drift = params["drift"]
    gap = params["gap"]
    # Summing opposite stitches cancels terms odd in their distance
    # from the centre. Evaluate six times the resulting quartic.
    pitch_square = gap * gap
    mixed = drift * (2 * offset - drift)
    leading = 3 * drift * drift + pitch_square
    quadratic = 6 * offset * (offset - drift) - pitch_square
    return (((leading * n + 4 * mixed) * n + quadratic) * n - mixed) * n // 6
