import random


TITLE = "Sailing regatta standings with one discarded race"
DESCRIPTION = (
    "The sheet lists boats alphabetically by fleet, then by the sum of their "
    "five best places in six races, with lower totals first and ties in entry order."
)


def make(n, seed):
    rng = random.Random(seed)
    fleets = ("Blue", "Gold", "Green", "Red", "Silver", "White")
    rows = []
    for offset, fleet in enumerate(fleets):
        sails = range(offset + 1, n + 1, len(fleets))
        if not sails:
            break
        # Each boat has one place per race, and each place is awarded once.
        races = [list(range(1, len(sails) + 1)) for _ in range(6)]
        for race in races:
            rng.shuffle(race)
        for sail, places in zip(sails, zip(*races)):
            rows.append((fleet, sail, places))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    places = row[2]
    return sum(places) - max(places)


def limit(n):
    return None
