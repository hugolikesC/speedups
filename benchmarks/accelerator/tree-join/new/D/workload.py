"""Compare two snapshots of copies eligible for a library hold queue."""

from random import Random


def _catalogue(rng, n, branches):
    editions = []
    copies = []
    work = 0
    while len(copies) < n:
        size = min(n - len(copies), rng.choice((1, 1, 2, 2, 3, 4, 6, 9, 15, 24)))
        formats = min(size, rng.choice((1, 1, 1, 2, 2, 3)))
        first = len(editions)
        for kind in range(formats):
            editions.append((1, work, first + kind, kind))

        # Give every listed edition a copy before assigning additional copies.
        for j in range(size):
            edition = first + (j if j < formats else rng.randrange(formats))
            change = rng.choice((-1, 0, 0, 0, 0, 0, 0, 1))
            copies.append((change, edition, rng.randrange(branches), len(copies)))
        work += 1
    return tuple(editions), tuple(copies), work


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 <= n <= 8192")
    rng = Random(seed)
    stock_per_branch = rng.randint(80, 180)
    branches = (n + stock_per_branch - 1) // stock_per_branch
    editions, copies, works = _catalogue(rng, n, branches)

    holds = []
    tickets = (n * rng.randint(50, 90) + 99) // 100
    for ticket in range(tickets):
        # Mix discovery by title with demand proportional to holdings.
        if rng.randrange(3) == 0:
            work = rng.randrange(works)
        else:
            edition = rng.choice(copies)[1]
            work = editions[edition][1]
        priority = rng.choice((1, 1, 1, 2))
        holds.append((priority, ticket, work, rng.randrange(branches)))

    departures = []
    limit = min(5, n // branches)
    for branch in range(branches):
        days = rng.randint(min(2, limit), limit)
        for weekday in rng.sample(range(5), days):
            departures.append((1, weekday, branch, rng.choice((9, 13, 16))))

    tables = (tuple(holds), editions, copies, tuple(departures))
    edges = ((0, 2, 1), (1, 2, 1), (2, 2, 2))
    return tables, edges, 3
