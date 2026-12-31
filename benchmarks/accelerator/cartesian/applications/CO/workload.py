"""Virtual glaze trials for blue pigment retained on ceramic test tiles."""

from random import Random


def _tile(rng):
    width = rng.choice((40, 50, 60, 75, 100)) + rng.randrange(-2, 3)
    height = width if rng.randrange(3) else width + rng.randrange(10, 41)
    margin = rng.randrange(1, 7)
    label_area = rng.choice((0, 0, 30, 48, 60))
    return width, height, margin, label_area


def _coats(rng):
    wet = rng.randrange(220, 641, 10)
    top = wet * rng.randrange(20, 51) // 100 if rng.randrange(4) else 0
    base = wet - top
    # Both coats drain on the same rack, with a little extra loss on top.
    loss = rng.randrange(13)
    return base, base * loss // 100, top, top * (loss + rng.randrange(3)) // 100


def _blend(rng):
    concentration = rng.randrange(10, 101)
    blue = rng.randrange(0, 1001, 25)
    if rng.randrange(5) == 0:
        return concentration, blue, 0, 0
    # The second coat either keeps or reverses the ratio of two pigments.
    upper_blue = blue if rng.randrange(2) else 1000 - blue
    return concentration, blue, rng.randrange(5, concentration + 1), upper_blue


def _formula():
    width, height, margin, label = (("col", 0, k) for k in range(4))
    base, drain, top, runoff = (("col", 1, k) for k in range(4))
    load, share, upper_load, upper_share = (("col", 2, k) for k in range(4))
    border = ("*", 2, margin)
    area = ("-", ("*", ("-", width, border), ("-", height, border)), label)
    first = ("*", ("-", base, drain), ("*", load, share))
    second = ("*", ("-", top, runoff), ("*", upper_load, upper_share))
    return ("*", area, ("+", first, second))


def generate(seed, n):
    """Return tile measurements, coating profiles, pigment blends and a formula."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer n from 1 through 8192")
    rng = Random(seed)
    tables = (
        tuple(_tile(rng) for _ in range(n)),
        tuple(_coats(rng) for _ in range((n + 3) // 4)),
        tuple(_blend(rng) for _ in range((n + 7) // 8)),
    )
    return tables, _formula()
