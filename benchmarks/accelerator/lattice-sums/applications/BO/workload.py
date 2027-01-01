"""Score tooth contact and delayed load transfer in a sampled gear simulation.

One tooth pitch spans a fixed number of encoder ticks. Each step moves at
most half a pitch. Floor division counts complete pitches at the end and
start of the step. A change in count marks a tooth crossing.

At every sample, charge points for squared distance in ticks from the
middle of the contact interval. A new tooth takes the load at the first
sample at or past the boundary. Each tick past that boundary adds one unit
to its preload. Charge an extra weight times this load index cubed at the
handoff. These are synthetic wear scores for comparing sampling schedules.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    pitch = rng.choice((12, 14, 16, 18, 20, 22, 24))
    advance = rng.randint(2, pitch // 2)
    phase = rng.randrange(pitch)
    start = (advance, phase, pitch)
    end = (advance, phase + advance, pitch)
    # At least 83 crossings per 1000 steps. None can occur consecutively.

    contact = rng.randint(1, 7)
    impact = rng.randint(1, 4)
    preload = rng.randint(1, 5)
    a, b, d = end

    # The final position within the pitch is a*x + b - d*y.
    # Expand contact * (position - pitch/2)**2.
    u = b - d // 2
    normal = (contact*u*u, 2*contact*a*u, -2*contact*d*u,
              contact*a*a, -2*contact*a*d, contact*d*d, 0, 0, 0, 0)

    # At a crossing, position is exactly the overshoot in ticks.
    # Add impact * (position + preload)**3.
    v = b + preload
    cube = (v**3, 3*a*v*v, -3*d*v*v, 3*a*a*v, -6*a*d*v, 3*d*d*v,
            a**3, -3*a*a*d, 3*a*d*d, -d**3)
    crossing = tuple(base + impact * extra for base, extra in zip(normal, cube))
    return n, end, ">", start, crossing, normal


def direct(n, left, rel, right, yes, no):
    """Track the encoder within one pitch and reset it on each crossing."""
    advance, offset, pitch = left
    position = right[1]
    middle = pitch // 2
    square = pitch * pitch
    contact = no[5] // square
    impact = -yes[9] // (pitch * square)
    preload = (yes[5] - no[5]) // (3 * impact * square) - offset

    score = 0
    for _ in range(n):
        position += advance
        if position >= pitch:
            position -= pitch
            load = preload + position
            score += impact * load * load * load
        error = position - middle
        score += contact * error * error
    return score
