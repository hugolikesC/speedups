"""Count raw bits in two recorder modes, walking back from the newest sample.

Timestamps are nanoseconds relative to the trigger. Each mode has a fixed
sampling interval and excludes the exact lower cutoff. The newest timestamp
is supplied by keyword, sometimes with every argument close to zero.
"""


def trace_bits(width, newest_ns):
    bits = 0
    for tick in range(newest_ns, -17, -7):
        bits += width
    return bits


def history_bits(width, *, newest_ns):
    bits = 0
    for tick in range(newest_ns, -1_000_000_000_000, -8):
        bits += width
    return bits


def witnesses():
    # With spacing s and distance D from the cutoff, the included sample
    # numbers k satisfy 0 <= k*s < D. Count complete intervals and one
    # more sample for any remainder, then multiply by the width in bits.
    million = 10**6
    trillion = 10**12
    edge = 7 * million - 17
    before = 7 * trillion - 17 - 1
    last = 10**15
    # In history mode the trigger lies exactly this many intervals above
    # the cutoff. A positive one-nanosecond shift adds a sample.
    base = trillion // 8
    return [
        (trace_bits, (12,), {"newest_ns": edge}, 12 * million),
        (trace_bits, (12,), {"newest_ns": edge + 1}, 12 * (million + 1)),
        (trace_bits, (), {"newest_ns": before, "width": 16}, 16 * trillion),
        (trace_bits, (64,), {"newest_ns": last}, 64 * ((last + 17 + 6) // 7)),
        (history_bits, (24,), {"newest_ns": -8}, 24 * (base - 1)),
        (history_bits, (24,), {"newest_ns": -1}, 24 * base),
        (history_bits, (24,), {"newest_ns": 0}, 24 * base),
        (history_bits, (24,), {"newest_ns": 1}, 24 * (base + 1)),
    ]
