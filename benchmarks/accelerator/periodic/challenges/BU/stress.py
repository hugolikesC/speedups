"""Commuting linear parts with order-sensitive affine offsets."""


def cases():
    # Two mirrors give a translation whose sign depends on order.
    yield "mirrors", (5,), (((-1, 7),), ((-1, -2),)), 2

    # The complete roster is the identity. The last partial roster is not.
    translate = ((1, 5),)
    reflect = ((-1, 5),)
    yield "partial", (-13,), (translate, reflect) * 8, 255

    # Complementary projections erase the linear part of the product.
    keep_x = ((1, 0, 4), (0, 0, -3))
    keep_y = ((0, 0, -7), (0, 1, 6))
    yield "project", (17, -12), (keep_x, keep_y), 128

    # Opposite shears undo the linear action, leaving a nonzero drift.
    forward = ((1, 2, 3), (0, 1, -4))
    backward = ((1, -2, 1), (0, 1, 5))
    yield "undo", (-8, 6), (forward, backward), 251

    # The two linear parts add the first and second superdiagonals.
    adjacent = ((1, 1, 0, 2), (0, 1, 1, -1), (0, 0, 1, 1))
    skip = ((1, 0, 1, -3), (0, 1, 0, 4), (0, 0, 1, -2))
    yield "cascade", (5, -7, 2), (adjacent, skip), 250

    # Two rotations and a translation, ending after both rotations.
    quarter = ((0, 1, 0, 0, 2), (0, 0, 1, 0, -3), (0, 0, 0, 1, 1), (1, 0, 0, 0, 0))
    half = ((0, 0, 1, 0, -4), (0, 0, 0, 1, 2), (1, 0, 0, 0, 5), (0, 1, 0, 0, 7))
    shift = ((1, 0, 0, 0, 3), (0, 1, 0, 0, 1), (0, 0, 1, 0, -1), (0, 0, 0, 1, 4))
    yield "turn", (6, -5, 9, -2), (quarter, half, shift), 254

    # The dense linear parts are I + kN with N(x,y) = (x-y,x-y).
    first = ((3, -2, 1), (2, -1, -1))
    second = ((4, -3, -4), (3, -2, 6))
    third = ((-3, 4, 9), (-4, 5, 3))
    yield "dense", (-5, 7), (first, second, third), 212

    # Opposite offsets cancel only when the transfer comes first.
    transfer = tuple(
        tuple(1 if j == i else 1000000 if j == i + 1 else 0 for j in range(8))
        + (-1 if i == 7 else 0,)
        for i in range(8)
    )
    restore = tuple(
        tuple(int(i == j) for j in range(8)) + (int(i == 7),)
        for i in range(8)
    )
    yield "large", (0,) * 7 + (-1,), (transfer, restore), 254
