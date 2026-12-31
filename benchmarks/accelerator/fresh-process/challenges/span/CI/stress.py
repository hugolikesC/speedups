"""Half-open range batches with long forward runs and occasional rewinds."""


def _leg(first, last, count):
    """Interpolate the two endpoints independently, including both windows."""
    a, b = first
    c, d = last
    return tuple(
        (a + (c - a) * i // (count - 1), b + (d - b) * i // (count - 1))
        for i in range(count)
    )


def cases():
    low, high = -(1 << 31), (1 << 31) - 1

    yield "void", (), ((0, 0),)
    yield "idle", (low, high), ()
    yield "singleton", (high,), ((0, 0), (0, 1), (1, 1), (0, 1))

    values = (low, 7, 7, -4, high, -9, 8)
    windows = ((0, 4), (1, 5), (2, 6), (3, 7), (0, 4), (0, 7), (7, 7))
    yield "expire", values, windows

    values = (low, low, 8, 8, high, high, 0, 0, 2, 2)
    windows = _leg((0, 5), (5, 10), 6) + ((1, 6), (2, 7), (6, 10))
    yield "ties", values, windows

    # Only the left endpoint rewinds, restoring a discarded maximum.
    values = tuple(high - i for i in range(33))
    windows = _leg((0, 21), (12, 33), 13) + _leg((4, 33), (20, 33), 9)
    yield "extend_left", values, windows

    # Only the right endpoint rewinds, removing the latest maximum.
    values = tuple(low + i for i in range(93))
    windows = _leg((0, 49), (24, 90), 25) + _leg((24, 74), (40, 93), 17)
    yield "trim_right", values, windows

    values = tuple((low, high)[(i // 64) % 2] if i % 64 == 0 else 0
                   for i in range(257))
    windows = _leg((0, 161), (96, 257), 49) + ((113, 113),)
    windows += _leg((113, 233), (137, 257), 25)
    yield "collapse", values, windows

    values = tuple(high if i % 11 < 3 else low for i in range(512))
    lap = _leg((0, 300), (212, 512), 54)
    yield "replay", values, lap + lap + _leg((1, 301), (212, 512), 54)

    values = tuple((i // 23) ** 2 for i in range(1535))
    windows = _leg((0, 1465), (70, 1535), 71) + _leg((2, 1462), (75, 1535), 74)
    yield "near_full", values, windows

    values = tuple(low + i * 17 if i < 2048 else high - (4094 - i) * 31
                   for i in range(4095))
    windows = _leg((0, 2305), (1790, 4095), 120)
    windows += _leg((7, 2700), (1703, 4095), 120)
    yield "two_laps", values, windows

    # Narrow spikes can disappear and later re-enter as the window shifts.
    values = tuple(low if i in (31, 1013, 3900) else
                   high if i in (320, 1537, 3080) else (i * 8191 % 10007) - 5003
                   for i in range(4096))
    windows = _leg((0, 3072), (1024, 4096), 80)
    windows += _leg((9, 2501), (1600, 4094), 80)
    windows += _leg((999, 3105), (1777, 4096), 80)
    yield "drift", values, windows
