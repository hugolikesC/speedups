"""Score a lumber yard's collection time estimates against recorded visits."""

SOURCE = "sum((visit[3] - desk[2] - visit[2] * route[3] * lift[2]) * (visit[3] - desk[2] - visit[2] * route[3] * lift[2]) * desk[3] * lift[3] for visit in pickups for route in routes if route[0] == visit[1] for desk in desks if desk[0] == route[1] for lift in trials if lift[0] == route[2])"


def direct(data):
    pickups = data["pickups"]
    routes = data["routes"]
    desks = data["desks"]
    trials = data["trials"]
    return sum(
        (visit[3] - desk[2] - visit[2] * route[3] * lift[2])
        * (visit[3] - desk[2] - visit[2] * route[3] * lift[2])
        * desk[3] * lift[3]
        for visit in pickups
        for route in routes if route[0] == visit[1]
        for desk in desks if desk[0] == route[1]
        for lift in trials if lift[0] == route[2]
    )


def generate(seed, n):
    """Generate visits and independent timing records for the same yard."""
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")
    state = seed % 2147483646 + 1

    def draw(bound):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * bound // 2147483647

    offices = min(8, (n + 15) // 16)
    classes = min(12, (n + 7) // 8)
    desk_seconds = [140 + draw(221) for _ in range(offices)]
    lift_seconds = [45 + draw(76) for _ in range(classes)]

    # Routes sharing an office can use different types of forklift.
    routes = tuple(
        (key, key % offices, (key % offices + key // offices) % classes,
         2 if draw(4) == 0 else 1)
        for key in range(min(64, (n + 3) // 4))
    )
    desk_count = min(n, 96, max(2 * offices, (n + 7) // 8))
    trial_count = min(n, 144, max(2 * classes, (n + 3) // 4))
    desks = tuple(
        (i % offices, i, desk_seconds[i % offices] + draw(51) - 25, 1 + draw(4))
        for i in range(desk_count)
    )
    trials = tuple(
        (i % classes, i, lift_seconds[i % classes] + draw(25) - 12, 1 + draw(4))
        for i in range(trial_count)
    )

    pickups = []
    for ticket in range(n):
        key, office, machine, handling = routes[draw(len(routes))]
        bundles = 1 + draw(7)
        elapsed = desk_seconds[office] + bundles * handling * lift_seconds[machine]
        pickups.append((ticket, key, bundles, elapsed + draw(181) - 90))
    return {"pickups": tuple(pickups), "routes": routes, "desks": desks, "trials": trials}
