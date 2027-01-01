"""Count service tickets completed one place away from their issue order.

Each ticket appears once in each list. A ticket counts if it moved exactly
one position earlier or later. Swapping two neighbours counts both tickets.
The simulated desk issues one ticket per minute. Jobs can run in parallel
and simultaneous completions retain issue order.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randint(100, 999)
    longest_job = rng.randint(4, 12)
    issued = list(range(first, first + n))
    completed = sorted(issued, key=lambda ticket: ticket + rng.randint(1, longest_job))
    return issued, completed


def total(issued, completed):
    original = {ticket: position for position, ticket in enumerate(issued)}
    return sum(abs(original[ticket] - position) == 1
               for position, ticket in enumerate(completed))


def check(issued, completed):
    # Each move by one crosses exactly one boundary, in either direction.
    count = 0
    for right in range(1, len(issued)):
        left = right - 1
        if issued[left] == completed[right]:
            count += 1
        if issued[right] == completed[left]:
            count += 1
    return count
