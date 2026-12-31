"""A regional walking guide with shared trailheads and reversible routes."""

from random import Random


def generate(seed, n):
    """Build a directory with exactly n ordered waypoint visits."""
    if not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 waypoint visits")
    rng = Random(seed)
    trail_count = (n + 7) // 8
    head_count = (trail_count + 1) // 2
    heads = []
    facilities = []
    markers = []

    # Each trailhead doubles as a landmark shared by its routes.
    for head in range(head_count):
        district = head // 6
        height = rng.randint(200, 1400)
        heads.append((1, district, head, height))
        markers.append((1, 0, head, height))
        count = min(n, rng.choice((1, 1, 2, 2, 3, 4, 5)))
        for kind in rng.sample(range(8), count):
            status = rng.choice((-1, 0, 1, 1, 1, 1, 1, 1, 1, 1))
            facilities.append((status, len(facilities), kind, head))

    lengths = [min(3, n)] * trail_count
    for _ in range(n - sum(lengths)):
        lengths[rng.randrange(trail_count)] += 1

    departures = []
    visits = []
    for trail, length in enumerate(lengths):
        start = trail if trail < head_count else rng.randrange(head_count)
        departures.append((1, start, trail, 1))
        district_start = start // 6 * 6
        nearby = tuple(i for i in range(district_start, min(district_start + 6, head_count))
                       if i != start)
        finish = None
        if nearby and rng.randrange(5) < 2:
            finish = rng.choice(nearby)
            departures.append((1, finish, trail, -1))

        visits.append((1, start, 0, trail))
        height = heads[start][3]
        for order in range(1, length):
            if finish is not None and order == length - 1:
                marker = finish
            else:
                marker = len(markers)
                height = max(0, height + rng.randint(-120, 160))
                priority = 2 if rng.randrange(5) == 0 else 1
                markers.append((priority, rng.randint(1, 7), marker, height))
            visits.append((1, marker, order, trail))

    tables = tuple(heads), tuple(facilities), tuple(departures), tuple(visits), tuple(markers)
    edges = ((0, 2, 3), (0, 2, 1), (2, 2, 3), (3, 1, 2))
    return tables, edges, 1
