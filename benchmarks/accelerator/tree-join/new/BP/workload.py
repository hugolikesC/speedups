"""Manufacturing lots, retained specimens and compatible inspection resources."""

from random import Random


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 specimens")
    rng = Random(seed)
    products = range(min(n, rng.randint(8, 24)))
    lines = min(len(products), rng.randint(2, 6))
    methods = range(min(n, rng.randint(5, 10)))
    stations = range(min(n, rng.randint(4, 12)))

    # Consecutive lots often come from one production run.
    lots = []
    samples = []
    product = rng.choice(products)
    while len(samples) < n:
        if lots and rng.randrange(3) == 0:
            product = rng.choice(products)
        lot = len(lots)
        priority = 2 if rng.randrange(8) == 0 else 1
        lots.append((priority, lot, product % lines, product))
        size = min(n - len(samples), rng.choice((2, 3, 4, 4, 5, 6)))
        for piece in range(size):
            # The last piece of a multi-piece lot is a reference specimen.
            sign = -1 if piece and piece == size - 1 else 1
            samples.append((sign, len(samples), piece, lot))

    # Product checks and station approvals each represent distinct alternatives.
    checks = []
    for product in products:
        size = min(rng.randint(1, 4), len(methods), n // len(products))
        for rank, method in enumerate(rng.sample(methods, size)):
            checks.append((2 if rank == 0 else 1, product, method, rank))

    approvals = []
    for method in methods:
        size = min(rng.randint(1, 3), len(stations), n // len(methods))
        for rank, station in enumerate(rng.sample(stations, size)):
            approvals.append((1, station, method, rank))

    # All benches and inspectors at a station support its approved methods.
    benches = []
    inspectors = []
    cap = min(3, n // len(stations))
    for station in stations:
        for position in range(rng.randint(1, cap)):
            active = 0 if rng.randrange(12) == 0 else 1
            benches.append((active, len(benches), station, position))
        for position in range(rng.randint(1, cap)):
            inspectors.append((1, len(inspectors), position, station))

    tables = tuple(map(tuple, (lots, samples, checks, approvals, benches, inspectors)))
    edges = ((0, 1, 3), (0, 3, 1), (2, 2, 2), (3, 1, 2), (3, 1, 3))
    return tables, edges, 2
