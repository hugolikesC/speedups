"""Plan broadcast coverage for league fixtures at neutral venues."""

from math import isqrt
from random import Random


def _fixtures(rng, n):
    # A double round robin supplies at least n distinct ordered pairings.
    clubs = range(isqrt(n - 1) + 2)
    schedule = [(h, a) for h in clubs for a in clubs if h != a]
    rng.shuffle(schedule)
    categories = range(rng.randrange(3, 7))
    usual = tuple(rng.choice(categories) for _ in clubs)
    ledger = []
    active = []
    while len(ledger) < n:
        if active and rng.randrange(12) == 0:
            # Reverse one earlier booking without cancelling it twice.
            i = rng.randrange(len(active))
            units, home, category, away = active[i]
            active[i] = active[-1]
            active.pop()
            ledger.append((-units, home, category, away))
        else:
            home, away = schedule.pop()
            category = usual[home] if rng.randrange(4) else rng.choice(categories)
            units = 1 if rng.randrange(8) else 2
            row = (units, home, category, away)
            active.append(row)
            ledger.append(row)
    return tuple(ledger)


def _options(rng, n, owners, cap):
    """Assign at least one option per owner and no more than n in total."""
    owners = sorted(set(owners))
    limit = min(cap, n // len(owners))
    option = 0
    for owner in owners:
        for _ in range(rng.randint(1, limit)):
            option += 1
            yield owner, option


def _commentary(rng, n, clubs):
    # A provisional team with no available crew remains a proposal.
    return tuple(
        (rng.choice((0, 1, 1, 1, 1, 2)), team, club, rng.randrange(5))
        for club, team in _options(rng, n, clubs, 3)
    )


def generate(seed, n):
    """Return six tables, their join tree and the fixture category column."""
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 fixture records")

    rng = Random(seed)
    fixtures = _fixtures(rng, n)
    categories = tuple(row[2] for row in fixtures)
    stock = (1, 1, 1, 2)

    # Venue ID, district, category. Camera setups depend on the venue.
    venues = tuple(
        (rng.choice(stock), site, rng.randrange(8), category)
        for category, site in _options(rng, n, categories, 4)
    )
    cameras = tuple(
        (rng.choice(stock), site, kit, rng.randrange(3))
        for site, kit in _options(rng, n, (row[1] for row in venues), 3)
    )
    home = _commentary(rng, n, (row[1] for row in fixtures))
    away = _commentary(rng, n, (row[3] for row in fixtures))
    outlets = tuple(
        (rng.choice(stock), category, outlet, rng.randrange(4))
        for category, outlet in _options(rng, n, categories, 2)
    )

    tables = (fixtures, venues, cameras, home, away, outlets)
    edges = ((0, 2, 3), (1, 1, 1), (0, 1, 2), (0, 3, 2), (0, 2, 1))
    return tables, edges, 2
