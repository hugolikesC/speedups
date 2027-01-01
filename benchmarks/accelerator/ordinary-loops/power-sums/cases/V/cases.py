"""Check reversed sampling grids, partial last strides and empty axes.

Opposite large origins make squared coordinates nearly cancel. Reversing
either traversal must preserve the charge for the same set of points.
"""


def balance(x0, x1, dx, y0, y1, dy):
    result = 17
    for x in range(x0, x1, dx):
        for y in range(y0, y1, dy):
            skew = x ** 2 - y ** 2
            result -= (skew ** 3) ** 2
    return result


def signed_error(x0, x1, dx, y0, y1, dy):
    return sum(
        (x + y) * ((x - y) ** 3) ** 2
        for x in range(x0, x1, dx)
        for y in range(y0, y1, dy)
    )


def weighted_error(x0, x1, dx, y0, y1, dy):
    # The extra linear weight raises the total degree from twelve to thirteen.
    result = 0
    for x in range(x0, x1, dx):
        for y in range(y0, y1, dy):
            skew = x ** 2 - y ** 2
            result += (x + y) * (skew ** 3) ** 2
    return result


def negative_side(x0, x1, dx, y0, y1, dy):
    # Filtering the rectangle changes which points contribute.
    return sum(
        (x + y) ** 2
        for x in range(x0, x1, dx)
        for y in range(y0, y1, dy)
        if x + y < 0
    )


def cases():
    h = 10**15 - 5000
    descending = (h, h - 76, -7, -h, -h - 381, -11)
    mixed = (h, h - 76, -7, -h, -h + 381, 11)
    mirror = (h, h - 135, -7, -h + 133, -h - 1, -7)
    return [
        # The first three grids have 383, 384 and 385 points.
        (balance, (h, h - 1, -7, -h, -h - 1148, -3), {}),
        (balance, (h, h - 109, -7, -h, -h - 258, -11), {}),
        (balance, descending, {}),
        # Reverse just x, just y, then both axes of the 385-point grid.
        (balance, (h - 70, h + 1, 7, -h, -h - 381, -11), {}),
        (balance, (h, h - 76, -7, -h - 374, -h + 1, 11), {}),
        (balance, (h - 70, h + 1, 7, -h - 374, -h + 1, 11), {}),
        (balance, mixed, {}),
        (signed_error, mixed, {}),
        # Reflection (x, y) -> (-y, -x) cancels every signed pair.
        (signed_error, mirror, {}),
        (signed_error, (-h, -h + 381, 11, h, h - 76), {"dy": -7}),
        (weighted_error, descending, {}),
        (weighted_error, mixed, {}),
        (negative_side, mixed, {}),
        (negative_side, (49, -54, -5, -23, 24, 2), {}),
        # An empty inner axis leaves the initial balance intact.
        (balance, (h, h - 900, -2, -h, -h - 1, 11), {}),
        (balance, (h, h + 1, -7, -h, -h - 381, -11), {}),
        # A zero inner stride raises only if the outer range yields a point.
        (signed_error, (h, h, -7, -h, -h - 381, 0), {}),
        (signed_error, (h, h - 1, -7, -h, -h - 381, 0), {}),
        (balance, (h, h - 76, 0, -h, -h, -11), {}),
    ]
