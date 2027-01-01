"""Negative offsets refer to the end of each table independently.

Two states can select one link but different fees. A negative link used
as a fee keeps its sign. Arrival billing moves before reading the fee,
and a write through a local alias must affect the next lookup.
"""


def departure(n, start, links, fees):
    state = start
    total = 0
    for i in range(n):
        total += fees[state]
        state = links[state]
    return total


def arrival(n, start, links, fees):
    state = start
    total = 0
    for i in range(n):
        state = links[state]
        total += fees[state]
    return total


def dual_use(n, table, start=0):
    state = start
    balance = 5
    for i in range(n):
        state, balance = table[state], balance - table[state]
    return balance


def from_last(n, links, fees):
    state = -1
    total = 0
    for i in range(n):
        total += fees[state]
        state = links[state]
    return total


def previous_fee(n, start, links, fees):
    charges = fees
    state = start
    total = 0
    for i in range(n):
        total += charges[state - 1]
        state = links[state]
    return total


def redeem(n, start, table):
    charges = table
    state = start
    total = 0
    for i in range(n):
        total += charges[state]
        charges[state] = 0
        state = table[state]
    return total


def cases():
    shared = [1, 2, 0]
    signed = [1, -1, -3]
    links = (-1, -2)
    fees = (5, 12, 33)
    return [
        (departure, (601, 0, shared, shared), {}),
        (arrival, (601, 0, shared, shared), {}),
        (dual_use, (601, shared), {}),
        (dual_use, (602, signed), {"start": -3}),
        (departure, (7, -1, signed), {"fees": signed}),
        # Both 0 and -2 index the first link. Their initial fees differ.
        (departure, (901, 0, links, fees), {}),
        (departure, (901, -2, links, fees), {}),
        (arrival, (901, 0, links, fees), {}),
        (from_last, (512, (0, 1, -3), (4, 9, 18)), {}),
        # Only the link table accepts -4. Moving first avoids an error.
        (arrival, (503, -4, [1, 1, 1, 1], [4, 9]), {}),
        (departure, (503, -4, [1, 1, 1, 1], [4, 9]), {}),
        (dual_use, (2, [-3, 1]), {}),
        (from_last, (0, [], []), {}),
        (previous_fee, (711, 0, links, fees), {}),
        (redeem, (511, -1, [1, 2, -2]), {}),
        (redeem, (1, -1, (1, 2, -2)), {}),
    ]
