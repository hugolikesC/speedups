"""Total the cost of unfilled minibus seats before a tour group departs.

The dispatcher holds just enough minibuses for everyone checked in. The
first minute starts with the initial riders. Another party of the same size
checks in each minute after that. Each empty seat costs a fixed number of
cents per minute. A completely full last minibus adds no charge.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    seats = rng.choice((12, 14, 16, 18, 20, 24))
    party_size = rng.randint(2, 6)
    initial_riders = rng.randint(1, 4) * party_size
    cents_per_seat = rng.randint(1, 8)
    return n, initial_riders, party_size, seats, cents_per_seat


def total(n, initial_riders, party_size, seats, cents_per_seat):
    return sum(
        ((-party_size * i - initial_riders) % seats) * cents_per_seat
        for i in range(n)
    )


def check(n, initial_riders, party_size, seats, cents_per_seat):
    capacity = 0
    riders = initial_riders
    cost = 0
    for _ in range(n):
        while capacity < riders:
            capacity += seats
        cost += (capacity - riders) * cents_per_seat
        riders += party_size
    return cost
