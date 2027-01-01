"""Moving first charges the destination. Both right-hand expressions in
a parallel assignment still see the departure stop, unless the charge
explicitly follows the link. A final destination can be invalid without
being read, and right-hand evaluation order decides which lookup fails.
"""


def departure(n, start, links, fares):
    stop = start
    balance = 17
    for i in range(n):
        balance += fares[stop]
        stop = links[stop]
    return balance


def arrival(n, start, links, fares):
    balance = 17
    stop = start
    for i in range(n):
        stop = links[stop]
        balance += fares[stop]
    return balance


def move_first(n, start, links, fares):
    stop = start
    balance = 17
    for i in range(n):
        stop, balance = links[stop], balance + fares[stop]
    return balance


def debit_first(n, start, links, fares):
    stop = start
    balance = -17
    for i in range(n):
        balance, stop = balance - fares[stop], links[stop]
    return balance


def explicit_arrival(n, start, links, fares):
    stop = start
    balance = 17
    for i in range(n):
        stop, balance = links[stop], balance + fares[links[stop]]
    return balance


def indexed_stops(n, start, links, fares):
    stop = start
    balance = 17
    # Each iteration overwrites the stop selected by the previous move.
    for stop in range(n):
        stop, balance = links[stop], balance + fares[stop]
    return balance


def cases():
    # Each lap sums to zero. Only departures include the feeder stop.
    route = (600, 0, (1, 2, 3, 1), (101, 13, -19, 6))
    chain = (501, 0, tuple(range(1, 502)), (3,) * 501)
    return [
        (departure, route, {}),
        (arrival, route, {}),
        (move_first, route, {}),
        (debit_first, route, {}),
        (explicit_arrival, route, {}),
        (arrival, (0, 9, [], []), {}),
        (arrival, (1, -1, (1, 0), (7, -4)), {}),
        (move_first, (1, -1, (1, 0), (7, -4)), {}),
        # Stop 501 is reached on the last move but has no fare.
        (departure, chain, {}),
        (arrival, chain, {}),
        (move_first, chain, {}),
        # Both lookups fail. The link is a tuple and the fare table a list.
        (move_first, (503, 1, (0,), [7]), {}),
        (debit_first, (503, 1, (0,), [7]), {}),
        # A missing departure fare does not prevent charging arrivals.
        (arrival, (509, 0), {"links": [1, 1], "fares": [None, 8]}),
        (departure, (509, 0), {"links": [1, 1], "fares": [None, 8]}),
        (indexed_stops, (512, 0, [0] * 512, list(range(512))), {}),
    ]
