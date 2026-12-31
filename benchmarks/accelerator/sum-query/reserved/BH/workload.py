"""Compare local and visiting-branch loan quotes for alto saxophone cases."""

from math import isqrt


SOURCE = "sum(lot[2] * (booking[3] - booking[2] * (lot[3] + policy[3]) - policy[2] - 2 * quote[2] - quote[3] - prep[1] * prep[2] - prep[3]) for booking in bookings for quote in couriers if quote[0] == booking[0] for lot in lots if lot[1] != booking[1] for prep in preparation if prep[0] == lot[0] for policy in policies if policy[0] == lot[0])"


def direct(data):
    bookings = data["bookings"]
    couriers = data["couriers"]
    lots = data["lots"]
    preparation = data["preparation"]
    policies = data["policies"]
    return sum(
        lot[2] * (booking[3] - booking[2] * (lot[3] + policy[3])
                  - policy[2] - 2 * quote[2] - quote[3] - prep[1] * prep[2] - prep[3])
        for booking in bookings
        for quote in couriers if quote[0] == booking[0]
        for lot in lots if lot[1] != booking[1]
        for prep in preparation if prep[0] == lot[0]
        for policy in policies if policy[0] == lot[0]
    )


def generate(seed, n):
    """Build five equally sized extracts from a synthetic instrument loan desk."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 records per extract")
    stream = seed % 2147483646 + 1

    def draw(size):
        nonlocal stream
        stream = 16807 * stream % 2147483647
        return stream * size // 2147483647

    def shuffled(rows):
        for j in range(len(rows) - 1, 0, -1):
            k = draw(j + 1)
            rows[j], rows[k] = rows[k], rows[j]
        return tuple(rows)

    branches = 2 + isqrt(n)
    origin = draw(branches)
    bookings, couriers, lots, preparation, policies = [], [], [], [], []
    for i in range(n):
        # Ticket, receiving branch, rental days, all-in local quote in cents.
        days = 2 + draw(20)
        local = 500 + draw(401) + days * (180 + draw(261))
        bookings.append((i, (origin + i) % branches, days, local))

        # A second offer can go to the previous ticket, leaving this one open.
        # Quote ID distinguishes offers even when the amounts match.
        ticket = i - 1 if i % 2 and draw(4) == 0 else i
        couriers.append((ticket, i, 375 + draw(601), 35 + draw(96)))

        # Lot, lending branch, interchangeable cases, daily rental in cents.
        lots.append((i, (origin + 1 - i) % branches, 1 + draw(5), 90 + draw(171)))
        # Lot, cleaning minutes, labor cents per minute, supplies in cents.
        preparation.append((i, 4 + draw(9), 28 + draw(23), 40 + draw(111)))
        # Lot, policy ID, fixed cover charge and daily premium in cents.
        insured = i - 1 if i % 2 and draw(5) == 0 else i
        policies.append((insured, i, 80 + draw(241), 6 + draw(30)))

    return {
        "bookings": shuffled(bookings),
        "couriers": shuffled(couriers),
        "lots": shuffled(lots),
        "preparation": shuffled(preparation),
        "policies": shuffled(policies),
    }
