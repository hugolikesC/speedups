"""Squared travel between pocket approach points on two robot fixtures."""

from random import Random


def _layout(rng, n, stepped):
    width = rng.choice((4, 6, 8) if stepped else (6, 8, 10))
    depth = rng.choice((3, 4, 5, 6))
    pitch_u = 1000 * rng.choice((22, 26, 30))
    pitch_v = 1000 * rng.choice((28, 32, 36))
    base = 1000 * rng.randrange(20, 46)
    rise = 1000 * rng.choice((8, 12, 16)) if stepped else 0
    lift = 1000 * rng.randrange(12, 25)
    rail = 1000 * rng.choice((5, 8, 10))

    # Trace alternate rows in opposite directions. Each reload introduces
    # a single common placement shift across the entire fixture.
    rows = []
    for i in range(n):
        pocket = i % (width * depth)
        if pocket == 0:
            du = rng.randrange(-250, 251)
            dv = rng.randrange(-250, 251)
            dz = rng.randrange(-100, 101)
        level, slot = divmod(pocket, width)
        col = width - 1 - slot if level % 2 else slot
        u = (2 * col + 1 - width) * pitch_u // 2 + du
        v = (2 * level + 1 - depth) * pitch_v // 2 + dv
        seat = base + level * rise + dz
        clearance = lift + rail if col in (0, width - 1) else lift
        rows.append((u, v, seat, clearance))
    return tuple(rows)


def _square(delta):
    return "*", delta, delta


def generate(seed, n):
    """Return n observations per fixture and an exact squared-distance formula."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected an integer n from 1 through 8192")
    seeds = Random(seed)
    tray = _layout(Random(seeds.getrandbits(64)), n, False)
    rack = _layout(Random(seeds.getrandbits(64)), n, True)

    # The rack is a quarter turn counterclockwise from the tray, with its
    # center 600 mm to the right and 80 mm forward. All fields use micrometres.
    u, v, seat, lift = (("col", 0, k) for k in range(4))
    a, b, shelf, gap = (("col", 1, k) for k in range(4))
    dx = ("-", ("-", 600000, b), u)
    dy = ("-", ("+", 80000, a), v)
    dz = ("-", ("+", shelf, gap), ("+", seat, lift))
    expr = ("+", ("+", _square(dx), _square(dy)), _square(dz))
    return (tray, rack), expr
