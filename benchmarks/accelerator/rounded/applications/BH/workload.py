"""Audit travel credits for pickups along a toll road.

Each pickup marker represents one trip to a common depot. The carrier bills
every yard, but the toll authority rounds distance down to completed miles.
Each successive full mile has a slightly higher toll. A fixed travel credit
offsets each trip. The signed balance is in hundredths of a cent.
"""

from random import Random


def generate(seed, n):
    draw = Random(seed).randint
    spacing = draw(1, 4)
    approach = draw(1, 5280)
    yards_per_mile = 1760
    per_yard = draw(3, 6)
    first_toll = draw(700, 1800)
    half_step = draw(1, 5)
    credit = draw(5, 20) * 10000

    # The first y tolls sum to first_toll*y + half_step*y*(y-1).
    # An even rate increment keeps every expanded coefficient integral.
    c = (per_yard * approach - credit, per_yard * spacing,
         first_toll - half_step, 0, 0, half_step, 0, 0, 0, 0)
    return n, spacing, approach, yards_per_mile, c


def direct(n, a, b, d, c):
    per_yard = c[1] // a
    credit = per_yard * b - c[0]
    first_toll = c[2] + c[5]
    increment = 2 * c[5]
    balance = 0
    for marker in range(n):
        yards = a * marker + b
        miles = yards // d
        # Sum the progression from the first to the last charged mile.
        last_toll = first_toll + (miles - 1) * increment
        toll = miles * (first_toll + last_toll) // 2
        balance += per_yard * yards + toll - credit
    return balance
