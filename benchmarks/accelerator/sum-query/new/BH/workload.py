"""Net cost to replenish complete workshop stationery kits."""


SOURCE = "sum((shelf[3] - shelf[2]) * (need[2] * room[1] + need[3] * (room[1] * room[2] + room[3])) * (offer[2] - offer[3]) for shelf in shelves for room in rooms if room[0] == shelf[0] for need in requirements if need[0] <= shelf[1] for offer in offers if offer[0] == need[1])"


def direct(data):
    shelves = data["shelves"]
    rooms = data["rooms"]
    requirements = data["requirements"]
    offers = data["offers"]
    return sum(
        (shelf[3] - shelf[2])
        * (need[2] * room[1] + need[3] * (room[1] * room[2] + room[3]))
        * (offer[2] - offer[3])
        for shelf in shelves
        for room in rooms if room[0] == shelf[0]
        for need in requirements if need[0] <= shelf[1]
        for offer in offers if offer[0] == need[1]
    )


def generate(seed, n):
    """Create n shelves of whole-room kits across a network of workshops."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 shelves")

    # Use integer draws with fixed arithmetic across Python versions.
    state = seed % 2147483646 + 1

    def choose(size):
        nonlocal state
        state = (48271 * state) % 2147483647
        return state * size // 2147483647

    # Minimum tier, article number, units per table and units per person.
    # Higher tiers add highlighting and presentation supplies.
    requirements = (
        (1, 101, 0, 1),  # pens
        (2, 102, 0, 1),  # highlighters
        (3, 103, 2, 0),  # markers
        (1, 104, 0, 1),  # notepads
        (1, 105, 1, 0),  # pencil sharpeners
        (1, 106, 1, 1),  # pencils including a spare at every table
        (2, 107, 2, 0),  # sticky note pads
        (2, 108, 0, 1),  # folders
        (3, 109, 1, 0),  # tape rolls
        (3, 110, 4, 0),  # poster sheets
        (3, 101, 2, 0),  # spare pens for presentation tables
    )[:n]
    # Article number, contracted supplier, unit price and rebate in cents.
    typical = (36, 89, 115, 145, 75, 25, 124, 48, 165, 44)
    offers = []
    for article, price in enumerate(typical[:n], 101):
        cents = price + choose(price // 4 + 1)
        offers.append((article, 1 + choose(3), cents, choose(cents // 6 + 1)))

    rooms = []
    shelves = []
    while len(shelves) < n:
        rid = len(rooms)
        # Room number, tables, seats per table and facilitators.
        rooms.append((rid, 2 + choose(9), 3 + choose(4), 1 + choose(2)))
        tiers = min(1 + choose(3), n - len(shelves))
        for tier in range(1, tiers + 1):
            target = 3 + choose(8) + 3 - tier
            # The basic workshop runs daily and always needs a refill.
            on_hand = choose(target + int(tier > 1))
            shelves.append((rid, tier, on_hand, target))

    return {
        "shelves": tuple(shelves),
        "rooms": tuple(rooms),
        "requirements": requirements,
        "offers": tuple(offers),
    }
