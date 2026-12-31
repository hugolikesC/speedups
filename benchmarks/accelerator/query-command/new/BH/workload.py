"""Quote pallet transfers through a reusable crate exchange."""

SOURCE = "sum(lot[2] + pickup[1] + leg[1] + slot[1] + lot[1] * (pickup[2] + leg[2] - slot[2]) for lot in lots for pickup in pickups if pickup[0] == lot[0] for leg in deliveries if leg[0] != lot[0] for slot in appointments if slot[0] == leg[0])"


def direct(data):
    lots = data["lots"]
    pickups = data["pickups"]
    deliveries = data["deliveries"]
    appointments = data["appointments"]
    return sum(
        lot[2] + pickup[1] + leg[1] + slot[1] + lot[1] * (pickup[2] + leg[2] - slot[2])
        for lot in lots
        for pickup in pickups if pickup[0] == lot[0]
        for leg in deliveries if leg[0] != lot[0]
        for slot in appointments if slot[0] == leg[0]
    )


def generate(seed, n):
    """Generate independent lists of lots, freight options and intake slots."""
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 rows per table")

    # Use fixed integer arithmetic for reproducibility across Python versions.
    state = seed % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    sites = min(n, max(2, (n + 4) // 5))
    busy = (sites + 3) // 4
    zones = [1 + draw(9) for _ in range(sites)]

    def site_for(i):
        # Two standard rounds where possible, then extra offers at busy sites.
        if i < 2 * sites:
            return i % sites + 1
        return 1 + draw(busy if draw(3) == 0 else sites)

    def shuffled(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    lots = []
    pickups = []
    deliveries = []
    appointments = []
    for i in range(n):
        origin = site_for(i)
        lots.append((origin, 8 * (3 + draw(10)), 120 + draw(201), i + 1))

        origin = site_for(i)
        fee = 340 + 145 * zones[origin - 1] + draw(241)
        pickups.append((origin, fee, 2 + draw(7), i + 1))

        destination = site_for(i)
        fee = 370 + 160 * zones[destination - 1] + draw(301)
        deliveries.append((destination, fee, 2 + draw(9), i + 1))

        destination = site_for(i)
        appointments.append((destination, 100 + draw(201), 4 + draw(17), i + 1))

    return {
        "lots": shuffled(lots),
        "pickups": shuffled(pickups),
        "deliveries": shuffled(deliveries),
        "appointments": shuffled(appointments),
    }
