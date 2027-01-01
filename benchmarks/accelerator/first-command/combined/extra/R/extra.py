"""Wayfinding and seating budgets for an outdoor festival, in cents."""

from random import Random as _Random


def _signs(seed):
    rng = _Random(seed)
    spacing = rng.randint(4, 9)
    center = spacing * rng.randint(3, 15)
    radius = rng.randint(9, 23)
    offset = rng.randint(0, radius - 1)
    stake = rng.randint(320, 680)
    weighted = stake + rng.randint(175, 410)
    haul = rng.randint(1, 4)
    return spacing, center, radius, offset, stake, weighted, haul


def curve(seed, n):
    """Quote one sign per stop, with weighted stands on a circular plaza.

    Stops lie along a straight path offset from the plaza center. A cart
    brings each sign from the path entrance and returns empty. Distances
    are in metres and haul is the cost per metre in either direction.
    """
    spacing, center, radius, offset, stake, weighted, haul = _signs(seed)
    # Include the paved rim. The squared distance to the center is
    # (spacing*x - center)^2 + offset^2.
    stand = ("if", "<=", spacing**2, -2*spacing*center,
             center**2 + offset**2 - radius**2, weighted, stake)
    return n, ("+", stand, ("*", 2*spacing*haul, "x"))


def curve_direct(seed, n):
    """Price each stand from its position and add the return trip."""
    spacing, center, radius, offset, stake, weighted, haul = _signs(seed)
    total = 0
    for stop in range(n):
        distance = stop * spacing
        if (distance - center)**2 + offset**2 <= radius**2:
            total += weighted
        else:
            total += stake
        total += 2 * distance * haul
    return total


def _seats(seed):
    rng = _Random(seed + 1)
    front = rng.randint(420, 780)
    widening = rng.randint(12, 39)
    pitch = rng.randint(46, 60)
    chair = rng.randint(135, 310)
    clip = rng.randint(3, 12)
    carry = rng.randint(1, 5)
    return front, widening, pitch, chair, clip, carry


def rounded(seed, n):
    """Hire whole chairs and clips for a seating area that widens each row.

    Clear widths and seat pitch are in centimetres. Each row fits at least
    one chair. Each adjacent pair needs one clip. Workers charge per chair
    per row carried from the staging strip just ahead of the first row.
    """
    front, widening, pitch, chair, clip, carry = _seats(seed)
    # y chairs need y-1 clips and travel x+1 rows each.
    c = (-clip, 0, chair + clip + carry, 0, carry, 0, 0, 0, 0, 0)
    return n, widening, front, pitch, c


def rounded_direct(seed, n):
    """Fit each row and invoice its chairs, clips and handling separately."""
    width, widening, pitch, chair, clip, carry = _seats(seed)
    total = 0
    for depth in range(1, n + 1):
        seats = width // pitch
        total += seats * chair + (seats - 1) * clip
        total += seats * depth * carry
        width += widening
    return total
