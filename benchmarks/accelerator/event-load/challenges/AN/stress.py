"""Pointwise cancellation, simultaneous changes and small residual loads."""


def cases():
    h = 10**15
    p = 2**49
    unit = 10**6

    # Layer i contributes one unit on both sides of each deeper shell.
    # Shell i therefore needs a correction of i+1 units at either end.
    layers = tuple((2 + i, 82 - i, 25000) for i in range(40))
    left = tuple((2 + i, 3 + i, -25000 * (i + 1)) for i in range(40))
    right = tuple((81 - i, 82 - i, -25000 * (i + 1)) for i in range(40))

    # The credits cancel every debit except over the middle three fifths.
    count = 2160
    edge = h // 5
    bulk = (((0, edge, unit),) * count + ((h - edge, h, unit),) * count
            + ((0, h, -unit),) * count)

    return (
        ("instant", 0, ((0, 0, unit), (0, 0, -17)), ()),
        ("refunds", 13, (
            (2, 10, 17), (7, 10, -5), (2, 10, 17), (2, 10, -17),
            (3, 3, unit), (7, 10, 5), (2, 10, -17),
        ), ((0, 13),)),
        ("crossing", 19, (
            (7, 18, 23), (1, 18, -23), (1, 11, 23), (7, 11, -23),
        ), ((0, 19),)),
        ("pyramid", 85, right + layers + left, ((0, 85),)),
        ("seams", h, (
            (1, h - 1, -400000), (p, p + 1, -600000), (0, h, unit),
            (0, 1, -400000), (p + 1, h, -600000), (h - 1, h, -400000),
            (0, p, -600000),
        ), ((0, h),)),
        ("pinholes", h, (
            (p + 1, p + 2, -unit), (0, h, unit),
            (p + 1, h, -unit), (0, p, -unit),
        ), ((-unit, 1), (0, h - 2), (unit, 1))),
        ("debit", 18, (
            (3, 14, 4), (0, 9, -9), (9, 11, -4), (3, 7, 5),
        ), ((-9, 3), (-5, 2), (0, 10), (4, 3))),
        ("overdraw", h, bulk, ((-count * unit, h - 2 * edge), (0, 2 * edge))),
    )
