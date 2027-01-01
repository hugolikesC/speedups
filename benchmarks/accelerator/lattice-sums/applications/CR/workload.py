"""Score possible turnaround times in a simulated leftward printhead sweep.

Each candidate x is a whole sampling interval from the first possible
turn. The controller requests the turn half an interval earlier. Both
readings use the column containing the head, rounding down even to the
left of the registration mark at column zero. Positions are in subpixels.

If the head changes column between request and turn, the simulator adds
settling ticks for registration. Each tick at the turnaround column costs
one point of delay plus the squared column offset from the mark. Sum the
costs of the alternative timings along one uninterrupted sweep. The
synthetic grid extends in both directions, with no end stops.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    grid = rng.choice((8, 16, 32, 64))
    # Odd travel and a power-of-two grid give a full cycle of residues.
    # Exactly travel // 2 residues cross a boundary during the half-step.
    travel = 2 * rng.randrange(grid // 8, 3 * grid // 8) + 1
    initial = rng.randint(5, 20) * grid + rng.randrange(grid)
    turn = (-travel, initial, grid)
    request = (-2 * travel, 2 * initial + travel, 2 * grid)

    normal = rng.randint(1, 3)
    delayed = normal + rng.randint(1, 4)
    yes = (delayed, 0, 0, 0, 0, delayed, 0, 0, 0, 0)
    no = (normal, 0, 0, 0, 0, normal, 0, 0, 0, 0)
    return n, turn, "<", request, yes, no


def direct(n, left, rel, right, yes, no):
    """A smaller turn column means the leftward sweep crossed a boundary."""
    step, position, grid = left
    preview_step, preview, scale = right
    delayed, normal = yes[5], no[5]
    cost = 0
    for _ in range(n):
        column = position // grid
        ticks = delayed if column < preview // scale else normal
        cost += ticks * (1 + column * column)
        position += step
        preview += preview_step
    return cost
