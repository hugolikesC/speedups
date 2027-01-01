"""Find the largest backlog increase over a complete window of minutes.

Sum the first window while advancing an iterator to the first new reading.
Pair each incoming reading with the one leaving the window. Accumulating
their differences from the first sum gives every window total in order,
including negative totals, without a copied slice or a list of sums.
"""

from itertools import accumulate, islice
from operator import sub


def total(changes, minutes):
    size = len(changes)
    if size < minutes or minutes == 0:
        return 0
    if minutes == size:
        return sum(changes)
    if minutes == 1:
        return max(changes)

    incoming = iter(changes)
    first = sum(islice(incoming, minutes))
    differences = map(sub, incoming, changes)
    return max(accumulate(differences, initial=first))
