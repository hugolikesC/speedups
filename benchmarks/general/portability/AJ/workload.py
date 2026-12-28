"""Look up the cheapest direct fare from a fixed transit terminal."""

from operator import itemgetter
from random import Random


def project(row):
    """The destination stop code on a fare offer."""
    return row[3]


def special(rows, requests):
    """Reverse order makes the earliest offer the last assignment per stop."""
    stops = map(itemgetter(3), reversed(rows))
    first = dict(zip(stops, range(len(rows) - 1, -1, -1)))
    return tuple(first.get(stop, -1) for stop in requests)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def sample(values, n):
        pool = list(values)
        return [pool.pop(pick(len(pool))) for _ in range(n)]

    offers = []
    shared = []
    branches = []
    terminals = []
    for corridor in range(8):
        start = 1000 + 100 * corridor
        trunk = list(range(start, start + 5))
        shared.extend(trunk)
        for branch in range(4):
            route = 101 + 4 * corridor + branch
            fork = start + 10 + 20 * branch
            local = list(range(fork, fork + 15))
            branches.extend(local)
            terminals.append(local[-1])
            base = 150 + 25 * pick(4)
            minutes = 0
            for position, stop in enumerate(trunk + local):
                minutes += 2 + pick(4)
                fare = base + 50 * (position // 5)
                offers.append((fare, minutes, route, stop))

    rows = tuple(sorted(offers))
    transfer_only = range(9000, 9100)
    popular = sample(shared, 3) + sample(terminals, 3)
    commuters = popular + [popular[pick(len(popular))] for _ in range(57)]
    commuters.extend(sample(transfer_only, 1))
    citywide = sample(shared + branches, 56) + sample(transfer_only, 8)
    return {
        "ordinary": (rows, tuple(sample(commuters, len(commuters)))),
        "adverse": (rows, tuple(sample(citywide, len(citywide)))),
    }
