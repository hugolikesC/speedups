"""Availability delays for sacks of books returned to a mobile library."""

from math import isqrt


SOURCE = "sum(sack[2] * (60 * (sack[3] + trip[2]) + trip[3] + desk[3] + (desk[1] + sack[2]) * desk[2]) for sack in sacks for trip in journeys if trip[1] == sack[1] for desk in intakes)"


def direct(data):
    sacks = data["sacks"]
    journeys = data["journeys"]
    intakes = data["intakes"]
    return sum(
        sack[2] * (60 * (sack[3] + trip[2]) + trip[3] + desk[3] + (desk[1] + sack[2]) * desk[2])
        for sack in sacks
        for trip in journeys if trip[1] == sack[1]
        for desk in intakes
    )


def generate(seed, n):
    """Sample stop returns, trips from the last stop and central desk shifts."""
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")
    cursor = seed & 0xffffffff

    def draw(limit):
        nonlocal cursor
        cursor = (1664525 * cursor + 1013904223) & 0xffffffff
        return (cursor * limit) >> 32

    routes = min(96, isqrt(2 * n))
    profiles = []
    sack_pool = []
    trip_pool = []
    for route in range(routes):
        stops = 3 + draw(8)
        drive = 12 + draw(42)
        visits = 1 + draw(5)
        volume = 1 + draw(3)
        profiles.append((stops, drive, volume))
        trip_pool.extend([route] * visits)
        sack_pool.extend([route] * (visits * volume))

    def sample(pool):
        # Include up to two rounds of coverage before sampling extra visits.
        labels = list(range(routes)) * min(2, n // routes)
        while len(labels) < n:
            labels.append(pool[draw(len(pool))])
        for i in range(n - 1, 0, -1):
            j = draw(i + 1)
            labels[i], labels[j] = labels[j], labels[i]
        return labels

    sacks = []
    for ticket, route in enumerate(sample(sack_pool)):
        stops, _, volume = profiles[route]
        books = 1 + draw(8 * volume)
        remaining = draw(stops) * (14 + draw(10))
        sacks.append((ticket, route, books, remaining))

    journeys = []
    for run, route in enumerate(sample(trip_pool)):
        drive = profiles[route][1] - 4 + draw(12)
        journeys.append((run, route, drive, 45 + draw(181)))

    intakes = tuple((shift, draw(91), 5 + draw(7), 20 + draw(55)) for shift in range(n))
    return {"sacks": tuple(sacks), "journeys": tuple(journeys), "intakes": intakes}
