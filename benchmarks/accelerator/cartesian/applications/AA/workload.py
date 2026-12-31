"""Carton space outside the components of a configurable flat-pack desk."""

from random import Random


def _top(rng):
    length = rng.choice((1000, 1100, 1200, 1200, 1400, 1400, 1600, 1800))
    if length <= 1200:
        width = rng.choice((550, 600, 650))
        core = rng.choice((16, 18, 22))
    else:
        width = rng.choice((650, 700, 750, 800))
        core = rng.choice((22, 25, 28))
    return length, width, core, rng.choice((1, 1, 2))


def _legs(rng):
    height = rng.randrange(680, 721, 5)
    side = rng.choice((36, 40, 45, 50, 55, 60))
    plate = side + rng.choice((24, 28, 32))
    gauge = rng.choice((4, 5, 6)) if side <= 45 else rng.choice((6, 8))
    return height, side, plate, gauge


def _hardware(rng):
    length = rng.randrange(120, 221, 10)
    width = rng.choice((75, 90, 100, 110))
    depth = rng.choice((30, 35, 40, 45, 50))
    return length, width, depth, rng.choice((1, 1, 1, 2))


def _padding(rng):
    side = rng.choice((8, 10, 12, 15))
    end = side + rng.choice((5, 10, 15))
    face = rng.choice((5, 8, 10, 12))
    return end, side, face, rng.choice((2, 3, 5))


def _formula():
    def fields(table):
        return tuple(("col", table, k) for k in range(4))

    def volume(x, y, z):
        return "*", ("*", x, y), z

    length, width, core, skin = fields(0)
    shaft, side, plate, gauge = fields(1)
    a, b, c, boxes = fields(2)
    end, edge, face, divider = fields(3)

    thickness = ("+", core, ("*", 2, skin))
    inside_length = ("+", length, ("*", 2, end))
    inside_width = ("+", width, ("*", 2, edge))
    inside_depth = ("+", ("+", thickness, plate), ("+", ("*", 2, face), divider))
    carton = volume(inside_length, inside_width, inside_depth)
    panel = volume(length, width, thickness)
    leg = ("+", volume(shaft, side, side), volume(plate, plate, gauge))
    kit = ("*", boxes, volume(a, b, c))
    return "-", ("-", carton, panel), ("+", ("*", 4, leg), kit)


def generate(seed, n):
    """Return top, leg set, hardware and padding options in millimetres."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    tables = (
        tuple(_top(rng) for _ in range(n)),
        tuple(_legs(rng) for _ in range(n)),
        tuple(_hardware(rng) for _ in range((n + 1) // 2)),
        tuple(_padding(rng) for _ in range((n + 3) // 4)),
    )
    return tables, _formula()
