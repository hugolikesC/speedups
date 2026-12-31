"""Exact duration histograms for simultaneous changes in signed loads."""


def cases():
    """Return eight immutable tests with independently derived answers."""
    horizon = 10**15
    unit = 1 << 19

    handoff = (
        (4, 8, -4), (0, 4, 7), (4, 9, 1), (1, 4, -2), (4, 4, -1_000_000),
    )
    balance = (
        (5, 8, -3), (2, 5, 12), (4, 6, -5),
        (5, 8, 11), (2, 5, -7), (5, 8, -3),
    )

    # At the cut, 8192 departures and 8192 arrivals lower the load by 2**33.
    cut = horizon // 4 + 13
    flip = ((cut, horizon, -unit), (0, cut, unit)) * 8192
    magnitude = 1 << 32

    # Each positive and negative pair leaves one unit for two ticks.
    t = horizon - 2
    residue = (
        ((t, horizon, 1_000_000),) * 4096
        + ((t, horizon, -999_999),) * 4096
        + ((t, horizon, -4097), (t + 1, horizon, -1))
    )

    # Alternate positive and negative arrivals before the common boundary.
    # The reflected intervals after it have the opposite signs.
    middle = 257
    fan = []
    for i in range(middle):
        w = 999_999 if i % 2 == 0 else -999_999
        fan.append((middle, 2 * middle - i, -w))
        fan.append((i, middle, w))

    # Every block contributes 1, 2, 1 across three adjacent spans.
    terrace = [(0, 13, -256)]
    for i in range(256):
        weight = 700_000 + 997 * i
        for a, b, residual in ((1, 4, 1), (4, 7, 2), (7, 10, 1)):
            terrace.extend(((a, b, weight), (a, b, residual - weight)))

    # The two occupied levels straddle the signed 32-bit boundary.
    edge = ((horizon - 1, horizon, unit), (0, 1, unit)) * 4096 + (
        (0, 1, -1), (horizon - 1, horizon, 1),
        (0, 0, 1_000_000), (horizon, horizon, -1_000_000),
    )
    pivot = 1 << 31
    instant = ((0, 0, -1_000_000), (0, 0, 999_999)) * 128

    return (
        ("handoff", 10, handoff, ((-3, 4), (0, 1), (1, 1), (5, 3), (7, 1))),
        ("balance", 9, balance, ((0, 5), (5, 4))),
        ("flip", horizon, flip, ((-magnitude, horizon - cut), (magnitude, cut))),
        ("residue", horizon, residue, ((-2, 1), (-1, 1), (0, t))),
        ("fan", 2 * middle, tuple(fan), ((-999_999, 129), (0, 256), (999_999, 129))),
        ("terrace", 13, tuple(terrace), ((-256, 4), (0, 6), (256, 3))),
        ("edge", horizon, edge, ((0, horizon - 2), (pivot - 1, 1), (pivot + 1, 1))),
        ("instant", 0, instant, ()),
    )
