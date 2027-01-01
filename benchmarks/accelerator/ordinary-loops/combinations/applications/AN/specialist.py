"""Price weekly sign-in sheets by counting filled and unused lines.

A list for m members leaves (-m) % 25 lines unused, including zero for
an empty list or an exact fit. If g is the greatest common divisor of the
weekly increase and 25, each cycle visits every count from 0 to 24 that
is congruent to the first count modulo g, once each in 25/g weeks. The
mean is the midpoint of the smallest and largest counts, an integer since
g is odd. Only the last partial cycle needs a loop of at most 24 steps.
"""

from math import gcd


def total(n, opening_members, weekly_additions, cents_per_sheet):
    filled = n * opening_members + weekly_additions * n * (n - 1) // 2
    spare = (-opening_members) % 25
    gap = gcd(weekly_additions, 25)
    tail = n % (25 // gap)

    # The counts run from spare % gap to spare % gap + 25 - gap in
    # some order. With no new members the period is one week.
    mean_unused = spare % gap + (25 - gap) // 2
    unused = (n - tail) * mean_unused
    for _ in range(tail):
        unused += spare
        spare = (spare - weekly_additions) % 25

    sheets = (filled + unused) // 25
    return sheets * cents_per_sheet
