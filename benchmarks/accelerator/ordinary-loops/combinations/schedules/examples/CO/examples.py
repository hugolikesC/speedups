"""Compare two production counters sampled once per second.

Both displays advance at the same rate and wrap from m - 1 to zero
a few seconds apart. Count the seconds on which the readings agree.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _case(n, tick, m, wrap_a, wrap_b, turns=0):
    # The wrap times set the two tick phases. Adding complete revolutions
    # to either origin changes its absolute count but leaves its display.
    u = turns * m * tick - wrap_a
    v = -wrap_b
    lead = min(wrap_a, wrap_b)
    gap = abs(wrap_b - wrap_a)

    # Here m > 1 and gap < tick. From the earlier tick until the later
    # one the hands differ by one modulo m. They agree for the rest of
    # every tick, including ticks on either side of a wrap.
    def mismatches_before(t):
        # Signed count relative to lead. Floor division also handles t < lead.
        ticks, part = divmod(t - lead, tick)
        return ticks * gap + min(part, gap)

    missed = mismatches_before(n) - mismatches_before(0)
    return n, tick, tick, m, u, v, n - missed


def examples():
    return [
        _case(0, 30, 10**12, 1, 2),
        _case(1, 60, 10**15, 0, 1),
        # End just before, within and just after a three-second disagreement.
        _case(12, 60, 10**12, 12, 15, 1),
        _case(13, 60, 10**12, 12, 15, 1),
        _case(15, 60, 10**12, 12, 15, 1),
        _case(16, 60, 10**12, 12, 15, 1),
        _case(127, 60, 10**12, -2, 1, -1),
        _case(1937, 59, 10**12 + 39, 52, 50, 1),
        _case(10**15, 1000, 10**12, 0, 3, 1),
        _case(10**15, 10**15 - 3, 10**15 - 7, 2, 4),
        _case(10**15, 31, 10**15, 10**15 - 2, 10**15),
        _case(10**15 - 5, 3600, 100_000_007, 52, 50, -1),
        _case(10**13 + 17, 86400, 10**9 + 7, 5, -4, 1),
        _case(10**14 + 321, 1_000_003, 100_000_007, 1_000_001, 1_000_008, -1),
        _case(10**15 - 1, 37, 10**12, 54, 54, 1),
    ]
