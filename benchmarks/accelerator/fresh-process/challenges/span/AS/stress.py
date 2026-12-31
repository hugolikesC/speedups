"""Empty range traffic interrupted by bursts of long range queries."""


def _gaps(n, count):
    points = (0, n) + tuple((n // 2 + 97 * i) % (n + 1) for i in range(count - 2))
    return tuple((p, p) for p in points)


def _pulse(n, ranges, before, after):
    gaps = _gaps(n, before + after)
    return gaps[:before] + ranges + gaps[before:]


def cases():
    low, high = -(1 << 31), (1 << 31) - 1
    yield "vacant", (), ((0, 0),) * 7
    yield "single", (low,), _pulse(1, ((0, 1),), 4, 4)
    yield "opposites", (low, 7, high), _pulse(3, ((0, 3),), 5, 3)

    yield "high_plateau", (high,) * 9, _pulse(9, ((0, 9), (1, 9), (0, 8)), 12, 11)
    yield "low_plateau", (low,) * 31, _pulse(31, ((0, 31), (1, 30), (2, 31)), 21, 13)

    values = (low,) + (0,) * 63 + (high,)
    trims = ((0, 65), (1, 65), (1, 64), (0, 64), (0, 65))
    yield "trim_edges", values, _pulse(65, trims, 32, 32)

    # Move the burst while preserving both ordered request subsequences.
    n = 1023
    values = tuple((i - 511) * 4_000_000 for i in range(n))
    burst = tuple((2 * i, n - (37 * i % 149)) for i in range(64))
    for label, before in (("early", 8), ("middle", 76), ("late", 144)):
        yield label, values, _pulse(n, burst, before, 152 - before)

    values = (low, high) * 2048
    yield "one_spike", values, _pulse(4096, ((0, 4096),), 175, 64)

    # Each inward step removes two values that sum to minus one.
    n = 4095
    values = tuple(high - i if i < n // 2 else low + n - 1 - i for i in range(n))
    nested = tuple((i, n - i) for i in range(96))
    yield "nested", values, _pulse(n, nested, 72, 72)

    n = 4096
    values = tuple((i % 127 - 63) * 32_000_000 for i in range(n))
    gaps = _gaps(n, 144)
    left = tuple((i, n - 700 + i) for i in range(48))
    right = tuple((700 - i, n - i) for i in range(48))
    yield "two_waves", values, gaps[:48] + left + gaps[48:96] + right + gaps[96:]
