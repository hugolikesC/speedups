"""Tentative concert holds across local venues and weekend blocks."""

from random import Random


def generate(seed, n):
    """Build a fresh immutable join workload for n promoter inquiries."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    rng = Random(seed)
    inquiries, openings, halls, crews, layouts, packages = [], [], [], [], [], []

    # One weekend window has up to four proposals with three crew offers each.
    windows = max(1, n // 12)
    block_limit = min(4, n // windows)
    crew_limit = min(3, n // (windows * block_limit))
    cities = max(1, windows // 12)
    hall_limit = min(5, n // cities)
    rig_count = min(3, hall_limit)
    layout_limit = min(4, n // (cities * hall_limit))
    package_limit = min(5, n // (cities * rig_count))

    local_sizes = []
    for city in range(cities):
        size = rng.randint(rig_count, hall_limit)
        local_sizes.append(size)
        for local in range(size):
            hall = city * 5 + local
            rig = city * 3 + local % rig_count
            capacity = rng.choice((300, 450, 600, 900, 1200, 1800))
            halls.append((1, capacity, hall, rig))
            # The standard layout keeps all seats. Other plans reserve floor area.
            for plan in range(rng.randint(1, layout_limit)):
                seats = capacity * (10 - plan) // 10
                layouts.append((rng.choice((1, 1, 1, 2)), hall, plan, seats))
        for spec in range(rig_count):
            rig = city * 3 + spec
            for model in range(rng.randint(1, package_limit)):
                vendor = city * 6 + rng.randrange(6)
                packages.append((rng.choice((1, 1, 1, 2)), model, rig, vendor))

    for window in range(windows):
        city = window % cities
        # Four possible start times per hall in this city and weekend.
        offers = rng.sample(range(local_sizes[city] * 4), rng.randint(1, block_limit))
        for rank, slot in enumerate(offers):
            hall = city * 5 + slot // 4
            block = window * 20 + slot
            openings.append((1, window, block, hall))
            # The primary hold has cover. Backup blocks may lack a crew.
            coverage = rng.randint(1 if rank == 0 else 0, crew_limit)
            for team in rng.sample(range(8), coverage):
                crew = city * 8 + team
                crews.append((rng.choice((0, 1, 1, 1)), crew, city, block))

    for ticket in range(n):
        window = rng.randrange(windows)
        city = window % cities
        # Regular promoters account for more inquiries than occasional clients.
        promoter = city * 20 + rng.randrange(rng.choice((4, 20, 20)))
        weight = rng.choice((-2, -1, 1, 1, 1, 1, 1, 1, 2))
        inquiries.append((weight, ticket, window, promoter))

    tables = (inquiries, openings, halls, crews, layouts, packages)
    edges = ((0, 2, 1), (1, 3, 2), (1, 2, 3), (2, 2, 1), (2, 3, 2))
    return tuple(map(tuple, tables)), edges, 3
