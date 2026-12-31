"""Material mass for modular office flooring and wall trim."""

from random import Random


def _room(rng):
    # Even dimensions place a rectangular service core centrally on the grid.
    width = 2 * rng.randint(6, 13)
    length = width + 2 * rng.randint(0, 8)
    if rng.randrange(3) == 0:
        return length, width, 0, 0
    return length, width, 2 * rng.randint(1, 3), 2 * rng.randint(1, 2)


def _layout(rng):
    band = rng.choice((1, 1, 1, 2))
    single, double = rng.choice(((1, 0), (2, 0), (1, 1), (0, 1), (2, 1)))
    glass = 2 * rng.randint(0, 5)
    return band, single, double, glass


def _materials(rng):
    tile = rng.randrange(875, 1376, 25)
    border = tile + rng.choice((0, 0, 0, 50, 100, 150))
    skirting = rng.randrange(90, 211, 10)
    threshold = rng.randrange(140, 361, 20)
    return tile, border, skirting, threshold


def _formula():
    length, width, core_x, core_y = (("col", 0, i) for i in range(4))
    band, single, double, glass = (("col", 1, i) for i in range(4))
    tile, border, skirting, threshold = (("col", 2, i) for i in range(4))

    inset = ("*", 2, band)
    inside = ("*", ("-", length, inset), ("-", width, inset))
    field_tiles = ("-", inside, ("*", core_x, core_y))
    border_tiles = ("-", ("*", length, width), inside)
    flooring = ("+", ("*", field_tiles, tile), ("*", border_tiles, border))

    walls = ("*", 2, ("+", ("+", length, width), ("+", core_x, core_y)))
    openings = ("+", ("*", 2, single), ("*", 4, double))
    trim = ("-", walls, ("+", openings, glass))
    profiles = ("+", ("*", trim, skirting), ("*", openings, threshold))
    return "+", flooring, profiles


def generate(seed, n):
    """Return room, layout and material samples with a mass expression in grams."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 rooms")
    rng = Random(seed)
    rooms = tuple(_room(rng) for _ in range(n))
    layouts = tuple(_layout(rng) for _ in range((n + 3) // 4))
    materials = tuple(_materials(rng) for _ in range((n + 7) // 8))
    return (rooms, layouts, materials), _formula()
