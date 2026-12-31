"""Consumable costs for a craft studio's group bookings."""

SOURCE = "sum(booking[2] * rule[2] * item[2] * item[3] for booking in bookings for rule in rules if rule[0] <= booking[1] for item in contents if item[0] == rule[1])"


def direct(data):
    bookings = data["bookings"]
    rules = data["rules"]
    contents = data["contents"]
    return sum(
        booking[2] * rule[2] * item[2] * item[3]
        for booking in bookings
        for rule in rules if rule[0] <= booking[1]
        for item in contents if item[0] == rule[1]
    )


def generate(seed, n):
    """Use a common price list and size schedule across all bookings."""
    state = seed & 0xFFFFFFFF

    def choose(width):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state * width) >> 32

    # Paint trays, card packs and cleanup pouches, in that order.
    # Each complete size band adds all its required supplies.
    kinds = ((1, 1, 6), (2, 2, 6), (3, 1, 12))[:n]
    rules = []
    for minimum in range(1, 37, 6):
        additions = [(minimum, kind, copies, capacity)
                     for kind, copies, capacity in kinds if (minimum - 1) % capacity == 0]
        if len(rules) + len(additions) > n:
            break
        rules.extend(additions)
        largest = minimum + 5

    # Pack type, stock code, quantity and reference price in cents.
    catalog = (
        (1, 101, 6, 34), (2, 201, 3, 18), (3, 301, 12, 6),
        (1, 102, 6, 24), (2, 202, 3, 11), (3, 302, 2, 16),
        (1, 103, 2, 65), (2, 203, 1, 32), (3, 303, 1, 22),
        (1, 104, 1, 44), (2, 204, 3, 9), (3, 304, 1, 45),
    )
    contents = tuple((kind, code, units, cents + choose(7) - 3)
                     for kind, code, units, cents in catalog[:n])
    # Booking number, participants per session, session count and studio.
    bookings = tuple((number, 1 + choose(largest), 1 + choose(4), 1 + choose(8))
                     for number in range(1, n + 1))
    return {"bookings": bookings, "rules": tuple(rules), "contents": contents}
