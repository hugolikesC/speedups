"""Estimate changes in museum inspection minutes by exhibition."""

from random import Random


def generate(seed, n):
    """Build a catalogue, its current displays and a fortnight of rota changes."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    rng = Random(seed)
    on_view = n - n // 8
    room_count = (on_view + 31) // 32
    material_count = min(12, max(1, n // 4))
    template_count = min(6, max(1, n // 3))

    # A template specifies when rounds start, in minutes from shift start.
    rounds = tuple(
        (1, 30 + 90 * step, template, step + 1)
        for template in range(1, template_count + 1)
        for step in range(rng.randint(1, min(n, 3)))
    )

    # Different materials call for different procedures on each round.
    checks = []
    for material in range(1, material_count + 1):
        tasks = rng.sample(range(1, 9), rng.randint(1, min(n, 4)))
        for position, task in enumerate(tasks, 1):
            checks.append((rng.randint(1, 2), position, task, material))

    # Each accession represents one object, occasionally a two-piece set.
    catalogue = tuple(
        (
            2 if rng.randrange(5) == 0 else 1,
            100_001 + i,
            rng.randint(1, material_count),
            rng.randint(1, 8),
        )
        for i in range(n)
    )

    galleries = []
    changes = []
    for i in range(room_count):
        room = 101 + 100 * (i // 9) + i % 9
        size = rng.choice((1, 2, 2, 2, 3, 4))
        galleries.append((1, room, size, 1 + i // 3))
        # One revision per affected day. A pending revision carries zero.
        count = min(n // room_count, rng.randint(2 + size, 4 + 2 * size))
        for day in rng.sample(range(1, 15), count):
            delta = rng.choice((-2, -1, -1, 0, 1, 1, 1, 2))
            changes.append((delta, rng.randint(1, template_count), day, room))

    # Place at least one object in each room. Larger rooms attract more
    # objects and more revisions. Cases hold up to four objects each.
    rooms = [g[1] for g in galleries]
    assignments = rooms + rng.choices(
        rooms, weights=[g[2] for g in galleries], k=on_view - room_count
    )
    occupancy = dict.fromkeys(rooms, 0)
    displays = []
    for room, obj in zip(assignments, rng.sample(catalogue, on_view)):
        case = 1 + occupancy[room] // 4
        occupancy[room] += 1
        displays.append((1, case, room, obj[1]))

    tables = (tuple(galleries), tuple(changes), tuple(displays),
              rounds, catalogue, tuple(checks))
    edges = ((0, 1, 3), (0, 1, 2), (1, 1, 2), (2, 3, 1), (4, 2, 3))
    return tables, edges, 3
