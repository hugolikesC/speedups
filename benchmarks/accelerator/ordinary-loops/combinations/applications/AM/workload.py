"""Count crew seconds spent reading erosion stakes along a riverbank.

On each visit the crew measures every stake in a monitored reach. The
downstream end advances by a fixed number of metres between visits.
Stakes are equally spaced. The last stake at or upstream of the fixed
start lies offset metres back, with 0 <= offset < spacing.

Exclude the start and include the downstream endpoint. A stake exactly
at the start is never read. A zero extension repeats the same reach.
With no visits or no stakes, the crew spends zero seconds on readings.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    spacing = rng.choice((5, 10, 15, 20, 25, 50))
    offset = rng.randrange(spacing)
    initial_length = rng.randint(0, 300)
    extension = rng.randint(0, 10)
    seconds_per_stake = rng.randint(20, 90)
    return n, initial_length, extension, offset, spacing, seconds_per_stake


def total(n, initial_length, extension, offset, spacing, seconds_per_stake):
    length = initial_length
    readings = 0
    for visit in range(n):
        readings += (length + offset) // spacing
        length += extension
    return readings * seconds_per_stake


def check(n, initial_length, extension, offset, spacing, seconds_per_stake):
    """Visit each stake once and count back from the last survey."""
    if n == 0:
        return 0
    last_length = initial_length + (n - 1) * extension
    seconds = 0
    for distance in range(spacing - offset, last_length + 1, spacing):
        if distance <= initial_length:
            visits = n
        else:
            # A newly reached stake implies a positive extension.
            visits = 1 + (last_length - distance) // extension
        seconds += visits * seconds_per_stake
    return seconds
