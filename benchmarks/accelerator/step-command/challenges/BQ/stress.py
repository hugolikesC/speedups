"""Eight exact controls for signed counter limits and period boundaries."""


def cases():
    low = -(1 << 63)
    limit = 10**15
    scale = 1 << 18
    jump = 1 << 17
    stride = 9224
    pairs, residue = divmod(-low, 2 * stride)
    ticks, remainder = divmod(-low, stride)
    even = 1 << 32
    toggle = (
        ((1, -1, -1, 0), (0, 1, 0, 1), (0, 0, -1, 1)),
    )
    periods = limit // 3
    return (
        (
            "laggedlimits",
            (-512, 0, 0, 0, 0),
            (
                (
                    (0, 0, 0, 0, 0, -512),
                    (scale, 0, 0, 0, 0, 0),
                    (0, scale, 0, 0, 0, 0),
                    (0, 0, scale, 0, 0, 0),
                    (0, 0, 0, -1, 0, -1),
                ),
            ),
            4,
            (-512, -(1 << 27), -(1 << 45), low, -low - 1),
        ),
        (
            "resetprefix",
            (-3, 1),
            (
                ((jump, 0, 0), (1, 0, 0)),
                ((jump, 0, 0), (-1, 1, 0)),
                ((-jump, 0, -1), (1, 1, 0)),
                ((0, 0, 4096), (0, 0, 0)),
            ),
            7,
            (low - 1, (1 << 46) - (1 << 29) + 4096),
        ),
        (
            "swappedlimits",
            (1 - residue, -residue),
            (
                ((0, 1, 1), (1, 0, -1)),
                ((0, 1, 1 - 2 * stride), (1, 0, -1 - 2 * stride)),
            ),
            2 * pairs + 1,
            (low + 1, low),
        ),
        (
            "insideminimum",
            (1, 0, 0),
            toggle,
            even,
            (low + 1, even, 0),
        ),
        (
            "belowminimum",
            (-1, 0, 1),
            toggle,
            even,
            (low - 1, even, 1),
        ),
        (
            "cancelledramp",
            (3 - remainder, -stride, 999999, 999999),
            (
                (
                    (1, 1, 0, 0, 0),
                    (0, 1, 1, -1, 0),
                    (0, 0, 1, 0, 0),
                    (0, 0, 0, 1, 0),
                ),
            ),
            ticks,
            (low + 3, -stride, 999999, 999999),
        ),
        (
            "opposingsums",
            (0, 0),
            (((2, 1, -1), (-1, 0, 0)),),
            limit,
            (-(limit * (limit + 1) // 2), limit * (limit - 1) // 2),
        ),
        (
            "staggeredtotals",
            (0, 0, 0),
            (
                ((1, -1, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0)),
                ((1, 0, 0, 0), (0, 1, 1, 0), (0, 0, 1, 0)),
                ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 1)),
            ),
            limit,
            (-(periods * (periods - 1) * (periods + 1) // 6),
             periods * (periods - 1) // 2, periods),
        ),
    )
