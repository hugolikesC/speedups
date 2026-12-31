"""Count bicycle and return-dock choices across sampled station occupancies."""


SOURCE = "sum(ride[2] * (origin[2] - hold[1] - hold[2]) * (target[3] - target[2] - block[1] - block[2]) for ride in rides for origin in pickups if origin[0] == ride[0] for hold in bikeholds if hold[0] == origin[1] for target in returns if target[0] == ride[1] for block in dockholds if block[0] == target[1])"


def direct(data):
    rides = data["rides"]
    pickups = data["pickups"]
    bikeholds = data["bikeholds"]
    returns = data["returns"]
    dockholds = data["dockholds"]
    return sum(
        ride[2] * (origin[2] - hold[1] - hold[2])
        * (target[3] - target[2] - block[1] - block[2])
        for ride in rides
        for origin in pickups if origin[0] == ride[0]
        for hold in bikeholds if hold[0] == origin[1]
        for target in returns if target[0] == ride[1]
        for block in dockholds if block[0] == target[1]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 through 8192 rows per table")
    state = seed & 0x7FFFFFFF

    def draw(bound):
        nonlocal state
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        return (state * bound) >> 31

    def shuffled(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    def observations(slots, returning):
        # Capacity stays fixed within a station and time band. Counts and
        # restrictions vary across sample days, linked by a scan identifier.
        capacities = [12 + 4 * draw(9) for _ in range(slots)]
        readings, holds = [], []
        for i in range(n):
            day, slot = divmod(i, slots)
            capacity = capacities[slot]
            parked = draw(capacity + 1)
            stock = capacity - parked if returning else parked
            broken = draw(min(stock, 3) + 1)
            reserved = draw(min(stock - broken, 5) + 1)
            code = 2 * slot + int(returning)
            scan = 2 * i + int(returning)
            readings.append((code, scan, parked, capacity))
            holds.append((scan, reserved, broken, day + 1))
        return shuffled(readings), shuffled(holds)

    def select(slots):
        # Some requests cluster around a smaller set of commuter hubs.
        return draw(slots if draw(4) else (slots + 3) // 4)

    origins = (n + 3) // 4
    targets = (n + 2) // 3
    rides = tuple((2 * select(origins), 2 * select(targets) + 1,
                   1 + draw(6), 5 + draw(36)) for _ in range(n))
    pickups, bikeholds = observations(origins, False)
    returns, dockholds = observations(targets, True)
    return {
        "rides": rides,
        "pickups": pickups,
        "bikeholds": bikeholds,
        "returns": returns,
        "dockholds": dockholds,
    }
