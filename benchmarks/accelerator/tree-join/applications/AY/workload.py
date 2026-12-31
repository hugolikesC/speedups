"""Queue revisions and available production routes for two-page print jobs."""

from random import Random


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer size from 1 through 8192")
    rng = Random(seed)

    # Central render workers advertise a profile, worker number and version.
    workers = []
    profiles = min(n, rng.randrange(2, 7))
    for profile in range(profiles):
        slots = rng.randint(1, min(4, n // profiles))
        for _ in range(slots):
            workers.append((1, profile, len(workers), rng.randint(1, 3)))

    sites = (n + 99) // 100
    budget = n // sites
    catalogues = []
    recipes = []
    bins = []
    exits = []
    for site in range(sites):
        # Prefix local identifiers so stock at another site cannot match.
        base = 100 * site
        devices = min(budget, rng.randint(2, 5))
        stocks = min(budget // devices, rng.randint(2, 4))
        for p in range(devices):
            printer = base + p
            # All devices carry plain paper. The first also carries every specialty.
            for s in range(stocks):
                if s == 0 or p == 0 or rng.randrange(2):
                    bins.append((1, base + s, printer, s + 1))
            trays = rng.randint(1, min(3, budget // devices))
            for tray in range(trays):
                exits.append((1, tray + 1, site, printer))

        # Two layouts per stock when space permits. A duplex copy uses one
        # sheet and a simplex copy uses two. Some formats allow either.
        formats = min(budget, 2 * stocks)
        for f in range(formats):
            stock = base + f // 2
            if budget >= 2 * formats and rng.randrange(2):
                options = (1, 2)
            else:
                options = (rng.randint(1, 2),)
            for sheets in options:
                recipes.append((sheets, rng.randrange(profiles), base + f, stock))
        catalogues.append((base, formats, rng.randint(2, 5)))

    jobs = []
    for _ in range(n):
        base, formats, queues = rng.choice(catalogues)
        queue = base + rng.randrange(queues)
        layout = base + (rng.randrange(formats) if rng.randrange(3) else 0)
        delta = rng.choice((-2, -1, -1, 0, 1, 1, 1, 1, 1, 2, 2))
        jobs.append((delta, queue, layout, len(jobs)))

    tables = (tuple(jobs), tuple(recipes), tuple(workers), tuple(bins), tuple(exits))
    edges = ((0, 2, 2), (1, 1, 1), (1, 3, 1), (3, 2, 3))
    return tables, edges, 1
