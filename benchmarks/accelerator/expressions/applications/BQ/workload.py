"""Saturday rail rebooking options through a single interchange."""


def _draws(seed):
    # Fixed integer recurrence so the sample does not depend on library versions.
    state = (seed * 1_000_003 + 97) % 2_147_483_646 + 1

    def below(limit):
        nonlocal state
        state = (48_271 * state) % 2_147_483_647
        return state * limit // 2_147_483_647

    return below


def _cost():
    arrival = ("col", 0, 2)
    adults, children, credit = (("col", 1, i) for i in (1, 2, 3))
    departure, ride, express = (("col", 2, i) for i in (1, 2, 3))
    adult_fare, child_fare, fee = (("col", 3, i) for i in (1, 2, 3))
    tickets = ("+", ("*", adults, adult_fare), ("*", children, child_fare))
    difference = ("-", ("+", tickets, fee), credit)
    transfer_cost = ("*", 12, ("-", departure, arrival))
    ride_cost = ("+", ("*", 6, ride), express)
    per_person = ("+", transfer_cost, ride_cost)
    return ("+", difference, ("*", ("+", adults, children), per_person))


def generate(seed, n):
    """Return feeders, parties, onward trains and fares with their query."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    below = _draws(seed)
    inbound = (n + 31) // 32
    outbound = (n + 79) // 80
    walking = (6, 9, 12, 8, 7, 11)
    feeders = []
    for train in range(inbound):
        route = train % len(walking)
        planned = 360 + (2 * train + 1) * 990 // (2 * inbound)
        delay = below(11) - 2
        if below(10) == 0:
            delay += 15 + below(36)
        arrival = planned + delay
        feeders.append((route, train, arrival, arrival + walking[route]))

    parties = []
    for _ in range(n):
        adults = (1, 1, 1, 2, 2, 3, 4)[below(7)]
        children = (0, 0, 0, 1, 2, 3)[below(6)]
        paid = 100 * (15 + below(26))
        credit = adults * paid + children * (paid // 2)
        parties.append((below(inbound), adults, children, credit))

    services, fares = [], []
    for train in range(outbound):
        departure = 390 + (2 * train + 1) * 1020 // (2 * outbound)
        express = below(3) == 0
        ride = (48 if express else 72) + below(9)
        supplement = 400 if express else 0
        services.append((train, departure, ride, supplement))
        basic = 100 * (12 + below(12))
        fares.append((train, basic, basic // 2, 100))
        if below(4) != 0:
            flexible = basic + 100 * (3 + below(6))
            fares.append((train, flexible, flexible // 2, 0))

    tables = (tuple(feeders), tuple(parties), tuple(services), tuple(fares))
    edges = ((0, 1, "==", 0), (0, 3, "<=", 1), (2, 0, "==", 0))
    return tables, edges, 0, _cost()
