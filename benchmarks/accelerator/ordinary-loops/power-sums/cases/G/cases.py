"""Charges use the actual coordinates, even when the range runs backwards.

The stop can change by one unit and admit an extra point. Reversing the
same points must preserve the sum. A zero inner stride raises only if
the outer loop reaches the inner range.
"""


def marker_charge(start, stop, step):
    return sum(x ** 2 + 3 * x + 5 for x in range(start, stop, step))


def signed_moment(start, stop, step):
    # Opposite points cancel exactly in this eleventh power.
    total = 0
    for x in range(start, stop, step):
        cube = x ** 3
        total -= cube ** 3 * x ** 2
    return total


def grid_charge(left, right, dx, bottom, top, dy):
    # The degree is twelve. Close magnitudes cancel before the final power.
    total = 0
    for x in range(left, right, dx):
        for y in range(bottom, top, dy):
            gap = x ** 2 - y ** 2
            total += (gap ** 3) ** 2
    return total


def distance(start, stop, step):
    # Crossing zero makes this a piecewise charge.
    return sum(abs(x) for x in range(start, stop, step))


def cases():
    p = 10**15 - 10000
    return [
        # 383, 384 and 385 visits with spacing seven, then the reverse.
        (marker_charge, (p, p + 2681, 7), {}),
        (marker_charge, (p, p + 2688, 7), {}),
        (marker_charge, (p, p + 2689, 7), {}),
        (marker_charge, (p + 2688, p - 1, -7), {}),
        (marker_charge, (-p, -p - 1), {"step": -10**15}),
        (marker_charge, (-p, p, -3), {}),
        (marker_charge, (p, -p, 3), {}),
        (marker_charge, (-p, -p, -5), {}),
        (marker_charge, (p, p, 0), {}),
        (marker_charge, (-3, 7, 0), {}),
        # Shift the last included point to break exact cancellation.
        (signed_moment, (960, -961, -5), {}),
        (signed_moment, (960, -960, -5), {}),
        (signed_moment, (-p, -p + 1921, 5), {}),
        # The same 17 by 23 grid in both directions.
        (grid_charge, (p, p + 50, 3, -p, -p - 113, -5), {}),
        (grid_charge, (p + 48, p - 1, -3, -p - 110, -p + 1, 5), {}),
        (grid_charge, (4, 6, -2, 7, 7, 0), {}),
        (grid_charge, (4, 3, -2, 7, 7, 0), {}),
        (grid_charge, (801, 0, -2, -1, 1, -3), {}),
        (distance, (-1153, 1155, 4), {}),
        (distance, (1151, -1154, -4), {}),
    ]
