"""Probe polynomial charges when reversing a long stride changes the origin.

One endpoint lies a single unit from the reference. The opposite endpoint
can be nearly two quadrillion units away. Reversing the same samples must
preserve their sum, even when large charges cancel. Moving one reference
by one unit breaks that symmetry. The last power exceeds degree twelve.
"""


def distance(first, stop, step, reference):
    return sum((((x - reference)**2)**3)**2 for x in range(first, stop, step))


def skew(first, stop, step, center):
    balance = -3
    for x in range(first, stop, step):
        error = x - center
        balance += (error**3)**3 * error**2
    return balance


def contrast(first, stop, step, top, bottom):
    balance = 7
    for x in range(first, stop, step):
        left = top - x
        right = x - bottom
        balance -= ((left**3)**2)**2 - ((right**3)**2)**2
    return balance


def paired(a, b, dx, c, d, dy, top, bottom):
    score = 0
    for x in range(a, b, dx):
        for y in range(c, d, dy):
            left = top - x
            right = y - bottom
            score += ((left - right)**3)**3 * (left + right)**3
    return score


def higher(first, stop, step, reference):
    charge = 0
    for x in range(first, stop, step):
        error = x - reference
        charge += error * ((error**2)**3)**2
    return charge


def cases():
    top = 10**15 - 3
    gap = 2_000_000_000_003
    bottom = top - 974 * gap
    center = (top + bottom) // 2
    down = (top, bottom - 1, -gap)
    up = (bottom, top + 1, gap)

    tests = []
    for axis in (down, up):
        tests.extend([
            (distance, axis, {"reference": top + 1}),
            (distance, axis + (bottom - 1,), {}),
            (skew, axis + (center,), {}),
            (skew, axis + (center - 1,), {}),
            (contrast, axis + (top, bottom), {}),
            (contrast, axis + (top + 1, bottom), {}),
            (higher, axis + (top - 1,), {}),
        ])

    # With the same distances on both axes, transposed terms cancel.
    low = top - 26 * gap
    back = (top, low - 1, -gap)
    ahead = (low, top + 1, gap)
    tests.extend([
        (paired, back + ahead + (top, low), {}),
        (paired, ahead + back + (top, low + 1), {}),
        (distance, (top, top - 384 * gap, -gap, top), {}),
        (distance, (top, top - 384 * gap - 1, -gap, top), {}),
        (skew, (bottom, top, -gap, center), {}),
        (contrast, (top, bottom, 0, top, bottom), {}),
    ])
    return tests
