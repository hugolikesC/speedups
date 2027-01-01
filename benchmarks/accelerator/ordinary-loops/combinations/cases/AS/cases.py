"""Count seconds when two rotating spotlights illuminate the same sector.

The standard pair starts together on equal rings. Different ring sizes,
shifted clocks and shifted sector labels can change the overlap. The end
of the observation window may include one more coincident second.
"""


def overlap(n, left, right, sectors):
    return sum((t // left) % sectors == (t // right) % sectors for t in range(n))


def separate(n, left, right):
    return sum((t // left) % 4 != (t // right) % 4 for t in range(n))


def unequal_rings(n, left, right, inner, outer):
    return sum((t // left) % inner == (t // right) % outer for t in range(n))


def shifted_clock(n, left, right, sectors, shift):
    return sum(
        ((t + shift) // left) % sectors == (t // right) % sectors
        for t in range(n)
    )


def shifted_sector(n, left, right, sectors, shift):
    return sum(
        (t // left + shift) % sectors == (t // right) % sectors
        for t in range(n)
    )


def window(start, stop, step, left, right, sectors):
    return sum(
        (t // left) % sectors == (t // right) % sectors
        for t in range(start, stop, step)
    )


def through_last(last, left, right, sectors):
    return sum(
        (t // left) % sectors == (t // right) % sectors
        for t in range(last + 1)
    )


def cases():
    # The 7 and 11 second lamps on six sectors reset together at 462.
    return (
        (overlap, (461, 7, 11, 6), {}),
        (overlap, (462, 7, 11, 6), {}),
        (overlap, (463, 7, 11), {"sectors": 6}),
        (overlap, (385, 200, 199, 48), {}),
        (separate, (577, 9, 16), {}),
        (separate, (17, 5, 5), {}),
        (overlap, (0, 0, 11, 0), {}),
        (overlap, (500, 0, 11, 6), {}),
        (overlap, (1, 7, 11, 0), {}),
        (overlap, (510, -7, 11, 6), {}),
        (overlap, (510, 7, -11, 6), {}),
        (overlap, (603, 2.5, 4, 6), {}),
        (unequal_rings, (577, 9, 16, 4, 5), {}),
        (unequal_rings, (577, 9, 16, 4, -4), {}),
        (shifted_clock, (470, 7, 11, 6, 1), {}),
        (shifted_clock, (470, 7, 11, 6, -1), {}),
        (shifted_sector, (470, 7, 11, 6, 1), {}),
        (shifted_sector, (470, 7, 11, 6, -1), {}),
        (window, (-23, 511, 1, 7, 11, 6), {}),
        (window, (460, -7, -1, 7, 11, 6), {}),
        (window, (0, 12, 0, 7, 11, 6), {}),
        (through_last, (462, 7, 11, 6), {}),
    )
