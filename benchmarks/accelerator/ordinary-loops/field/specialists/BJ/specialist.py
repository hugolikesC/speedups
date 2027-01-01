"""Find the largest three-hour backlog change with three staggered iterators.

Start the middle and last readings one and two hours ahead. Two lazy additions
produce the sum of each complete window for max, with no slices or running
balance. A log of at most three readings contributes just its own sum.
"""

from operator import add


def total(changes):
    if len(changes) <= 3:
        return sum(changes)

    middle = iter(changes)
    last = iter(changes)
    next(middle)
    next(last)
    next(last)
    pairs = map(add, last, middle)
    return max(map(add, pairs, changes))
