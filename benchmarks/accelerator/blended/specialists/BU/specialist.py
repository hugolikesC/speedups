"""Total staff time for the greenhouse's morning inventory.

Charge the final number of racks on every morning, then subtract the
mornings before each new rack first appeared. The same sums of first
dates correct the clipboard and overflow charges. Only three prefixes
are ever needed, each in constant work for the available rack sizes.
"""

from math import isqrt


def _dates(m, a, step, base, tail):
    """Sum the first m rack opening dates, starting after the initial racks."""
    if tail is None:
        return m * (base + (m - 1) * step) // 2
    blocks, r = divmod(m, a)
    # Each full block is a*step later in total than its predecessor.
    # The last r entries also shift by blocks*step each.
    return blocks * (base + (m + r - 1) * step) // 2 + tail[r]


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, logging, (_, survey, overflow) = expr
    clipboard = logging[7][1]

    # The earliest survey starts on day six. The last one ends by day 32.
    seconds = 0
    if n > 6:
        centre = -survey[4] // 2
        radius = isqrt(centre * centre - survey[5])
        start = centre - radius
        end = centre + radius + 1
        if n > start:
            initial_trays = b - d + 1
            per_tray = survey[6][1]
            if n >= end:
                seconds = per_tray * (2 * radius + 1) * (initial_trays + a * centre)
            else:
                seconds = per_tray * (n - start) * (2 * initial_trays + a * (start + n - 1)) // 2

    first, residue = divmod(b, d)
    last = (a * (n - 1) + b) // d
    added = last - first
    # Initially at most two racks are occupied. Scanning starts at four
    # or more, and the overflow room always opens later still.
    if not added:
        return seconds + n * first * clipboard

    # New rack j, counting from zero, first appears on (offset + j*d)//a.
    offset = d - residue + a - 1
    if added == 1:
        return seconds + clipboard * (n * last - offset // a)

    step, rem = divmod(d, a)
    if not rem:
        base = 2 * (offset // a)
        tail = None
    else:
        # Every capacity is divisible by four. A nondividing arrivals
        # count is prime (3 or 5), so one block of a dates visits every
        # residue once. The block sums to offset + (a-1)*(d-1)//2.
        # Each following block shifts every date by d. The last r dates
        # add the shifted prefix, folded into the formula in _dates.
        step = d
        base = 2 * offset - a + 1
        one = offset // a
        two = one + (offset + d) // a
        if a == 3:
            tail = (0, one, two)
        else:
            three = two + (offset + 2 * d) // a
            tail = (0, one, two, three, three + (offset + 3 * d) // a)

    racks = n * last - _dates(added, a, step, base, tail)
    threshold = -logging[5]
    if last < threshold:
        return seconds + clipboard * racks

    # Before the first scan the maximum is threshold-1 racks. Replace
    # the scanner's setup and per-rack cost there with the clipboard rate.
    setup = logging[6][1]
    scan = logging[6][2][1]
    m = threshold - 1 - first
    days = (offset + m * d) // a
    early = (threshold - 1) * days - _dates(m, a, step, base, tail)
    seconds += scan * racks + setup * (n - days) + (clipboard - scan) * early

    if overflow and last > -overflow[5]:
        room = -overflow[5]
        opening = overflow[6][1]
        extra = overflow[6][2][1]
        m = room - first
        days = (offset + m * d) // a
        # Correct the negative excess on mornings that stayed in the main room.
        excess = racks - room * n + _dates(m, a, step, base, tail)
        seconds += opening * (n - days) + extra * excess
    return seconds
