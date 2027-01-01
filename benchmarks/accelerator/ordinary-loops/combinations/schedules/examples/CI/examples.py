"""Count equal readings on two production displays with aligned tick marks.

Both counters enter the same stage together. The faster counter then
spends progressively less time in the same stage as the slower one.
The display cycle is long enough to rule out a lead of a full cycle.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _prefix(t, fast, slow):
    """Signed count from the common tick to time t, excluding the right end."""
    if t < 0:
        # Reflect j to -1-j. Both floor quotients become -1 minus their
        # old values, preserving equality even at exact tick boundaries.
        return -_prefix(-t, fast, slow)

    # For stage k the overlap starts at k*slow and ends at (k+1)*fast.
    # Its positive lengths form an arithmetic progression with this drop.
    drop = slow - fast
    stages, tail = divmod(t, slow)
    full = min(stages, (fast + drop - 1) // drop)
    complete = full * fast - drop * full * (full - 1) // 2
    return complete + min(tail, max(0, fast - stages * drop))


def _case(n, a, b, shift=0, stage=0):
    # At position -shift both displays enter 'stage'. Subtracting that
    # common label gives floor quotients of the same signed time i+shift.
    # Their absolute difference is at most abs(i+shift), strictly below m.
    u, v = stage * a + shift, stage * b + shift
    m = 1 + abs(stage) + max(n, abs(shift), abs(n + shift))
    fast, slow = sorted((a, b))
    answer = _prefix(n + shift, fast, slow) - _prefix(shift, fast, slow)
    return n, a, b, m, u, v, answer


def examples():
    # In the long run each match loses two positions. The last match
    # starts after 14,999,999 slow ticks and has just two positions left.
    a, b = 30_000_000, 30_000_002
    last = (a // (b - a) - 1) * b
    unit = 10**12
    return [
        _case(0, 12, 15),
        _case(1, 12, 15),
        _case(14, 12, 15),
        _case(22, 12, 15),
        _case(24, 12, 15, stage=2),
        _case(47, 15, 12, stage=-1),
        _case(61, 12, 15),
        _case(35, 14, 20, shift=6, stage=3),
        _case(48, 14, 20, shift=-42),
        _case(48, 18, 36, shift=60, stage=2),
        _case(last, a, b),
        _case(last + 1, a, b, stage=3),
        _case(last + 2, b, a, stage=-2),
        _case(2 * last + 4, a, b, shift=-last-2, stage=1),
        _case(22 * unit + unit // 2, 6 * unit, 8 * unit, shift=-5 * unit, stage=2),
    ]
