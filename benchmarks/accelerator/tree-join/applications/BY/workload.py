"""Fan assembly tickets and compatible batches of parts."""

from random import Random


def _options(rng):
    # Parallel picking options for a lot. Zero denotes a hold.
    return rng.choice((1, 1, 1, 1, 2, 2, 0))


def _stock(rng, specs, capacity):
    """One to three lots per specification, with supplier and storage zone."""
    lots = []
    for spec in range(specs):
        for _ in range(rng.randint(1, capacity)):
            lots.append((_options(rng), spec, rng.randint(1, 6), rng.randint(1, 4)))
    return lots


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 assembly tickets")
    rng = Random(seed)
    models = (n + 3) // 4
    capacity = min(3, n // models)
    rims = (models + 1) // 2
    plugs = (models + 2) // 3
    finishes = (models + 5) // 6
    lines = min(16, models)
    tickets, housings, motors = [], [], []

    for ticket in range(n):
        model = ticket // 4
        line = 1 + (model + rng.randrange(2)) % lines
        finish = rng.randrange(finishes)
        if ticket % 4 == 3 and rng.randrange(4) == 0:
            finish = -1  # Custom coating yet to arrive.
        units = rng.choice((1, 1, 1, 2, 2, -1, -2, 0))
        tickets.append((units, line, model, finish))

    for model in range(models):
        for _ in range(rng.randint(min(2, capacity), capacity)):
            housings.append((_options(rng), model, rng.randrange(rims), rng.randint(1, 6)))
        for _ in range(rng.randint(1, capacity)):
            motors.append((_options(rng), rng.randint(1, 6), model, rng.randrange(plugs)))

    coatings = _stock(rng, finishes, capacity)
    gaskets = _stock(rng, rims, capacity)
    leads = _stock(rng, plugs, capacity)
    tables = (tickets, housings, motors, coatings, gaskets, leads)
    for table in tables:
        rng.shuffle(table)

    edges = ((0, 2, 1), (0, 2, 2), (0, 3, 1), (1, 2, 1), (2, 3, 1))
    return tuple(map(tuple, tables)), edges, 1
