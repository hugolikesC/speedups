"""Count nights when a campsite needs a second attendant.

The campsite opens empty. Two parallel lists count campers arriving and
departing each day. Count a night if the headcount after morning departures
and afternoon arrivals exceeds a fixed staffing threshold. A group staying
past the end of the report contributes only its nights within the report.
"""

from random import Random


def generate(seed, n):
    """Schedule parties for one to five nights, with more weekend arrivals."""
    rng = Random(seed)
    threshold = rng.randint(22, 38)
    weekday = rng.randrange(7)  # Monday is zero.
    arrivals = []
    departures = [0] * n
    for day in range(n):
        parties = rng.randrange(5)
        if weekday in (4, 5):
            parties += rng.randint(4, 7)
        incoming = 0
        for _ in range(parties):
            campers = rng.randint(1, 5)
            checkout = day + rng.choice((1, 2, 2, 2, 3, 4, 5))
            incoming += campers
            if checkout < n:
                departures[checkout] += campers
        arrivals.append(incoming)
        weekday = (weekday + 1) % 7
    return arrivals, departures, threshold


def total(arrivals, departures, threshold):
    occupancy = 0
    nights = 0
    for incoming, outgoing in zip(arrivals, departures):
        occupancy += incoming - outgoing
        if occupancy > threshold:
            nights += 1
    return nights


def check(arrivals, departures, threshold):
    """Recount all check-ins and check-outs through each night independently."""
    return sum(
        sum(arrivals[:end]) - sum(departures[:end]) > threshold
        for end in range(1, len(arrivals) + 1)
    )
