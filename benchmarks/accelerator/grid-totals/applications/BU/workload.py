"""Waiting time across possible timetables for two open-day demos.

The first demo starts x minutes after opening and takes 15 minutes,
including the walk to the second room. The second starts at minute 15+y.
The organizer sets a minimum and maximum break, and wants the midpoint
of the two starts inside a forecast peak arrival window. Twice this
midpoint is 15+x+y, so half-minute boundaries need no rounding.

A group from the first demo waits the full break. Each minute after
the group arrives, a fixed number of additional pairs joins the queue,
up to and including the start of the second demo. The score sums
person-minutes of waiting across all feasible timetables. The forecast
window, break policy and attendance vary between synthetic events.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    # With a nonnegative break, x cannot exceed the latest available y.
    # Scale the forecast to the span of possible midpoints before the
    # organizer's extra restrictions. Round the two limits outwards.
    last = max(0, height - 1)
    span = last + min(last, max(0, width - 1))
    early = span * rng.randint(16, 28) // 100
    late = (span * rng.randint(70, 84) + 99) // 100
    shortest = last * rng.randint(0, 6) // 100
    longest = (last * rng.randint(42, 65) + 99) // 100
    rules = ((1, -1, -shortest), (-1, 1, longest),
             (-1, -1, -early), (1, 1, late))

    group = rng.randint(8, 24)
    pairs = rng.randint(1, 4)
    # For a break of g=y-x minutes the extra pairs wait g-1,...,0.
    # The total is group*g + pairs*g*(g-1).
    linear = group - pairs
    c = (0, -linear, linear, pairs, -2*pairs, pairs, 0, 0, 0, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    """Test candidate second starts against both inclusive time windows."""
    if not width or not height:
        return 0
    shortest, longest = -rules[0][2], rules[1][2]
    early, late = -rules[2][2], rules[3][2]
    linear, pairs = c[2], c[3]
    total = 0
    for x in range(width):
        if x + shortest >= height or 2*x + shortest > late:
            break
        first = max(x + shortest, early - x)
        last = min(x + longest, late - x)
        if first > last:
            continue
        for y in range(height):
            if y > last:
                break
            if y >= first:
                gap = y - x
                total += gap * (linear + pairs*gap)
    return total
