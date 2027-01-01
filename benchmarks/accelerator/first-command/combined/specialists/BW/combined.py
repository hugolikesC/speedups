"""Energy for archive rack checks and cart time for incoming boxes."""

from math import isqrt


def solve_curve(data):
    """Charge all checks at LED power, then adjust the older lamp bank."""
    n, (_, watts, seconds) = data
    _, _, _, b, c, older, led = watts
    _, (_, travel, doors), check = seconds
    walk = travel[1] // 2
    partition, crossing_time = -doors[4], doors[5]

    # The door term already covers both crossings at and beyond the partition.
    elapsed = n * (check + walk * (n - 1)) + crossing_time * max(0, n - partition)
    # The monic quadratic has distinct integer roots, both in the old bank.
    gap = isqrt(b * b - 4 * c)
    first = (-b - gap) // 2
    if n <= first:
        return led * elapsed
    stop = min(n, first + gap + 1)
    old_time = (stop - first) * (check + walk * (first + stop - 1))
    # The old bank starts at rack 1 to 3, before the partition at rack 4 or later.
    old_time += crossing_time * max(0, stop - partition)
    return led * elapsed + (older - led) * old_time


def solve_rounded(data):
    """Sum handling and all cart trips by the first bay needing each load."""
    n, growth, offset, capacity, c = data
    base, remainder = divmod(offset, capacity)
    turn, stride = c[2], c[4] // 2
    # Every bay needs at least the initial number of trips.
    total = n * (c[0] + base * turn)
    total += n * (n - 1) // 2 * (c[1] + base * c[4])

    # Growth is 1..4. Each additional load starts at a threshold bay.
    # Advancing the load number by growth shifts the threshold by capacity.
    for load in range(1, growth + 1):
        first = (load * capacity - remainder + growth - 1) // growth
        if first >= n:
            break
        count = (n - 1 - first) // capacity + 1
        # One trip to each bay below t costs P(t) = t*(turn + stride*(t-1)).
        # Sum P(n) - P(first + shift) for shift = capacity * k, 0 <= k < count.
        shifts = capacity * count * (count - 1) // 2
        squares = capacity * shifts * (2 * count - 1) // 3
        total += count * (n - first) * (turn + stride * (n + first - 1))
        total -= shifts * (turn + stride * (2 * first - 1)) + stride * squares
    return total
