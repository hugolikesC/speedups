"""Count controller ticks when two rotating signs name the same boarding lane.

The labels run from zero to m - 1. Each observation window includes exactly
one change on sign A. Sign B can advance on every tick, even over a long run.
Signed offsets allow the displays to start partway through a label.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _visits(start, stop, label, b, m, v):
    """Count the ticks in [start, stop) when B shows one fixed label."""
    period = b * m
    cycles, tail = divmod(stop - start, period)
    # Shift the desired label to the first b positions in each period.
    # Every whole period contributes b, regardless of the starting phase.
    phase = (start + v - label * b) % period
    end = phase + tail
    # The tail can meet the initial block and cross the period boundary once.
    here = max(0, min(end, b) - phase)
    wrapped = min(b, max(0, end - period))
    return cycles * b + here + wrapped


def _case(n, a, b, m, u, v):
    initial, elapsed = divmod(u, a)
    tick = a - elapsed
    # At tick the next label already applies. A second change at n is outside.
    assert 0 < tick < n <= tick + a
    before = _visits(0, tick, initial % m, b, m, v)
    after = _visits(tick, n, (initial + 1) % m, b, m, v)
    return n, a, b, m, u, v, before + after


def examples():
    limit = 10**15
    switch = 100_000_000_001
    dwell = 123_000_000_000
    return [
        _case(2, 1, 1, 2, -1, -1),
        _case(11, 10, 2, 3, 0, 1),
        # B shows lane zero at both ends of A's first interval.
        _case(18, 11, 4, 3, 0, 2),
        _case(24, 13, 4, 5, -25, -12),
        _case(35, 18, 3, 3, -17, 1),
        _case(43, 31, 9, 7, 77, -96),
        _case(1999, 1000, 13, 37, -limit, limit),
        _case(2000, 1357, 7, 11, 1830, -999),
        # A changes at the first possible tick and at the last possible tick.
        _case(limit, limit, 1, 2, limit - 1, -limit),
        _case(limit, limit - 1, 1, 17, 0, limit),
        _case(limit, limit // 2, 37, 29, -limit, -limit),
        _case(limit - 1, limit - 17, 97, 1_000_003, -(limit // 3), limit - 7),
        # Both signs wrap from lane 7000 to lane zero at the same tick.
        _case(2 * switch + 1, dwell, 11, 7001, 7001 * dwell - switch, -switch),
        # B crosses many labels but never visits either of A's two lanes.
        _case(10**12 + 1, 10**12, 1, limit, 2 * 10**12 - 321, 10**14),
        # A period longer than the run still permits visits on both sides.
        _case(limit, limit, 3, limit, -500_000_000_000_003, -500_000_000_000_003),
        _case(limit, limit - 100, limit - 211, limit - 31,
              -456_789_012_345_678, -456_789_012_345_680),
    ]
