"""Sum the occupied neighbours reported by everyone in a seating block.

The map lists seats row by row, with 1 for occupied and 0 for empty.
The last row may be short. A neighbour sits directly left, right, ahead
or behind. Two adjacent occupants each report the other, contributing
two to the total. Diagonals do not count.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    seats_per_row = max(1, isqrt(2 * n))
    occupancy_percent = rng.randint(40, 95)
    seats = [int(rng.randrange(100) < occupancy_percent) for _ in range(n)]
    return seats, seats_per_row


def total(seats, seats_per_row):
    pairs = 0
    for index, occupied in enumerate(seats):
        if not occupied:
            continue
        # Check only the two neighbours earlier in row order.
        if index % seats_per_row and seats[index - 1]:
            pairs += 1
        if index >= seats_per_row and seats[index - seats_per_row]:
            pairs += 1
    return 2 * pairs


def check(seats, seats_per_row):
    occupied = [divmod(i, seats_per_row) for i, taken in enumerate(seats) if taken]
    return sum(
        1
        for row, col in occupied
        for other_row, other_col in occupied
        if abs(row - other_row) + abs(col - other_col) == 1
    )
