"""Total quoted cents for external book club allocations."""

SOURCE = "sum(offer[1] + (request[1] + request[2]) * (offer[2] + request[3] * offer[3]) for request in requests for offer in offers if offer[0] != request[0])"


def direct(data):
    requests = data["requests"]
    offers = data["offers"]
    return sum(offer[1] + (request[1] + request[2]) * (offer[2] + request[3] * offer[3]) for request in requests for offer in offers if offer[0] != request[0])


def generate(seed, n):
    """Sample club requirements and rental listings at eight branches."""
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 through 8192 rows")
    state = seed % 4294967296

    def draw(limit):
        # Fixed integer draws keep the sample independent of library versions.
        nonlocal state
        state = (22695477 * state + 1) % 4294967296
        return (state * limit) >> 32

    def branch(slot, hub_share):
        # Include the central branch and a satellite in each eight-row
        # intake. The remaining draws reflect different supply and demand.
        if slot == 0:
            return 1
        if slot != 1 and draw(100) < hub_share:
            return 1
        return 2 + draw(7)

    durations = (3, 4, 4, 4, 5, 6, 8)
    spares = (0, 0, 1, 1, 1, 2)
    handling = (35, 50, 60, 75)
    rental = (20, 25, 25, 30, 35, 45)
    requests, offers = [], []
    for i in range(n):
        home = branch(i % 8, 32)
        readers = 5 + draw(11) + draw(9)
        requests.append((home, readers, spares[draw(len(spares))],
                         durations[draw(len(durations))]))
        supplier = branch(i % 8, 72)
        shipping = (650 if supplier == 1 else 825) + 25 * draw(7)
        offers.append((supplier, shipping, handling[draw(len(handling))],
                       rental[draw(len(rental))]))
    return {"requests": tuple(requests), "offers": tuple(offers)}
