"""Daily dock fees on a repeating barge route.

The number of days can be large even for two docks, or supplied by
default. An unused dock's fee has no bearing on the trip. An invalid
link can also go unnoticed if the final destination is never indexed.
"""


def departures(days, start, links, prices):
    cents = 0
    dock = start
    for day in range(days):
        cents += prices[dock]
        dock = links[dock]
    return cents


def arrivals(links, prices, start=0, *, days=1825):
    cents = 0
    dock = start
    for day in range(days):
        dock = links[dock]
        cents += prices[dock]
    return cents


def two_year_contract(start, links, prices):
    cents = 0
    dock = start
    for day in range(730):
        dock, cents = links[dock], cents + prices[dock]
    return cents


def cases():
    trips = [
        (departures, (days, 0, [1, 2, 1], [80, 75, 95]), {})
        for days in (3, 383, 384, 385, 9017)
    ]
    trips.extend([
        (departures, (2, 0, [1, 0, 2], [45, 55, 10**30]), {}),
        (departures, (611, 0, [1, 0, 2], [45, 55, 10**30]), {}),
        (arrivals, ([1, 0], [45, 55]), {}),
        (arrivals, ((1, 0), (45, 55), -1), {"days": 384}),
        (arrivals, (None, None), {"days": 0}),
        (arrivals, ([1, 0], [45, 55]), {"days": 385}),
        (two_year_contract, (0, [1, 0], [45, 55]), {}),
        (two_year_contract, (0, [1, 0, None], [45, 55, "closed"]), {}),
        (departures, (1, 0, "1", [45, 55]), {}),
        (departures, (2, 0, "1", [45, 55]), {}),
        (arrivals, ("1", [45, 55]), {"days": 1}),
        (departures, (385, 0, [0], None), {}),
        (arrivals, (False, [45]), {}),
        (departures, (-1, 0, None, "closed"), {}),
        (arrivals, ([0], [45], 0), {"start": 0, "days": 1}),
    ])
    return trips
