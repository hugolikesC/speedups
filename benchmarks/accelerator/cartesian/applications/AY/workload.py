"""Plastic requirements for a range of model railway kit orders."""

from random import Random


def _starter(rng):
    # Each oval needs twelve curves. Turnouts replace straight sections.
    ovals = rng.choice((1, 1, 1, 2))
    per_side = rng.randint(3, 7)
    sidings = rng.randrange(3)
    turnouts = sidings + 2 * (ovals - 1)
    straight = 2 * ovals * per_side - turnouts + sidings * rng.randint(1, 4)
    return straight, 12 * ovals, turnouts, sidings


def _expansion(rng):
    # Each pair records the number of branches and straights per branch.
    loops, sidings = rng.choice(((1, 0), (1, 1), (2, 0), (0, 1), (0, 2), (0, 3)))
    return (loops, rng.randint(3, 7) if loops else 0,
            sidings, rng.randint(1, 4) if sidings else 0)


def _lot(rng):
    # The same moulding lot affects all four plastic masses in milligrams.
    scale = rng.randint(130, 170)
    return tuple(scale * units + rng.randint(-50, 50) for units in (23, 27, 43, 12))


def _order(rng):
    # A starter occupies two carton slots and an expansion occupies one.
    attached = rng.choice((0, 0, 1, 1, 1, 2))
    loose = rng.choice((0, 0, 0, 0, 1, 2, 3, 4))
    return rng.randint(1, 12), 24 // (2 + attached), attached, loose


def _columns(table):
    return tuple(("col", table, field) for field in range(4))


def _add(first, *rest):
    for term in rest:
        first = ("+", first, term)
    return first


def _mul(a, b):
    return "*", a, b


def _formula():
    base = _columns(0)
    loops, length, sidings, depth = _columns(1)
    masses = _columns(2)
    cartons, per_carton, attached, loose = _columns(3)

    starter_mass = _add(*(_mul(qty, mass) for qty, mass in zip(base, masses)))
    straights = _add(_mul(loops, length), _mul(sidings, depth))
    points = _add(_mul(2, loops), sidings)
    expansion_mass = _add(_mul(straights, masses[0]), _mul(points, masses[2]),
                          _mul(sidings, masses[3]))
    starters = _mul(cartons, per_carton)
    expansions = _add(_mul(starters, attached), loose)
    return _add(_mul(starters, starter_mass), _mul(expansions, expansion_mass))


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer from 1 through 8192")
    rng = Random(seed)
    tables = (
        tuple(_starter(rng) for _ in range((n + 3) // 4)),
        tuple(_expansion(rng) for _ in range((n + 3) // 4)),
        tuple(_lot(rng) for _ in range((n + 1) // 2)),
        tuple(_order(rng) for _ in range(n)),
    )
    return tables, _formula()
