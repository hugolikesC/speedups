"""Project the change in print coverage after queue policy migrations."""

from random import Random


def _job(rng):
    # Impressions include copies. Larger reports often require duplex.
    kind = rng.randrange(12)
    copies = rng.choice((1, 1, 1, 2, 3, 5))
    if kind < 5:
        return copies * rng.randint(1, 3), 0, 0, 0
    if kind < 10:
        pages = rng.randint(2, 48)
        color = rng.randrange(2)
        duplex = int(pages >= 5 and rng.randrange(5) != 0)
        return copies * pages, color, duplex, 0
    # Drawings use large sheets and print on one side.
    return copies * rng.randint(1, 8), int(rng.randrange(5) != 0), 0, 1


def _printers(rng):
    # Units in the group, color hardware, duplex unit, large paper tray.
    kind = rng.randrange(10)
    if kind < 4:
        return rng.randint(5, 24), 0, rng.randrange(2), 0
    if kind < 8:
        return rng.randint(2, 10), int(rng.randrange(4) != 0), 1, 0
    return rng.randint(1, 3), 1, rng.randrange(2), 1


def _migration(rng):
    # Old color and duplex permissions followed by the proposed permissions.
    other = rng.randrange(2)
    change = rng.randrange(10)
    if change < 4:
        return other, 0, other, 1
    if change < 7:
        return 1, other, 0, 1
    if change < 9:
        return 0, other, 1, other
    return other, 1, other, 0


def _allows(required, available):
    # For integer flags only the required but unavailable case gives zero.
    return ("-", 1, ("*", required, ("-", 1, available)))


def _projection():
    pages, color, duplex, large = (("col", 0, k) for k in range(4))
    units, ink, sides, tray = (("col", 1, k) for k in range(4))
    old_color, old_duplex, new_color, new_duplex = (("col", 2, k) for k in range(4))

    def accepted(permit_color, permit_duplex):
        color_ok = _allows(color, ("*", ink, permit_color))
        duplex_ok = _allows(duplex, ("*", sides, permit_duplex))
        return ("*", color_ok, duplex_ok)

    change = ("-", accepted(new_color, new_duplex), accepted(old_color, old_duplex))
    return ("*", ("*", pages, units), ("*", _allows(large, tray), change))


def generate(seed, n):
    """Return jobs, printer groups and queue changes with a signed projection."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    tables = (
        tuple(_job(rng) for _ in range(n)),
        tuple(_printers(rng) for _ in range((n + 9) // 10)),
        tuple(_migration(rng) for _ in range((n + 24) // 25)),
    )
    return tables, _projection()
