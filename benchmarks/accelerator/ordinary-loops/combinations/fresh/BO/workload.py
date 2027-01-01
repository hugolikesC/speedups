"""Count vehicle bookings for successive departures of an event shuttle.

Demand starts at a forecast passenger count and grows by a fixed number
of people per departure. Each vehicle has the same number of passenger
seats. A partially filled vehicle needs a full booking for that journey.
The answer counts each use of a vehicle, even if it returns for a later
departure. Empty journeys need no bookings.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    seats = rng.choice((8, 12, 16, 24, 35, 49, 53))
    passengers = rng.randint(0, 3 * seats)
    growth = rng.randint(1, 6)
    return n, passengers, growth, seats


def total(n, passengers, growth, seats):
    bookings = 0
    for _ in range(n):
        bookings += (passengers + seats - 1) // seats
        passengers += growth
    return bookings


def check(n, passengers, growth, seats):
    """Number riders from zero and count the first rider of each vehicle."""
    return sum(len(range(0, passengers + trip * growth, seats)) for trip in range(n))
