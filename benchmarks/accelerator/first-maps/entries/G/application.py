"""Count possible pickup times for an individual garden tool."""


def label():
    return "Garden tool lending pickup options"


def unique(seed, n):
    # One bit per hour, six hours per day for six days. The stride is odd,
    # so this walk visits each of the 2**36 calendars once before repeating.
    origin = seed * 0x1_368A_D42F
    mask = (1 << 36) - 1
    return tuple((origin + i * 0x9_E377_9B97) & mask for i in range(n))


def convert(item):
    """Count starts with two free loan hours and a free hour for servicing."""
    count = 0
    for _ in range(6):
        day = item & 0b111111
        count += (day & (day >> 1) & (day >> 2)).bit_count()
        item >>= 6
    return count


def fast(items):
    """Count across all six days at once, masking out overnight starts."""
    n = len(items)
    if not n:
        return ()
    starts = 0b001111_001111_001111_001111_001111_001111
    x = items[0]
    if n == 1 or (x == items[-1] and items.count(x) == n):
        return ((x & (x >> 1) & (x >> 2) & starts).bit_count(),) * n

    if n >= 16:
        counts = dict.fromkeys(items)
        if 3 * len(counts) <= 2 * n:
            for x in counts:
                counts[x] = (x & (x >> 1) & (x >> 2) & starts).bit_count()
            return tuple(map(counts.get, items))

    return tuple([(x & (x >> 1) & (x >> 2) & starts).bit_count() for x in items])
