"""Count the gardening tools present on a 32-hook storage board."""


def label():
    return "Garden tool board occupancy"


def unique(seed, n):
    """Generate distinct snapshots separated by one pickup or return."""
    start = 0xAAAAAAAA ^ ((seed * 65537) & 0xFFFFFFFF)
    return tuple(start ^ (i ^ (i >> 1)) for i in range(n))


def convert(item):
    """Each set bit represents one occupied hook."""
    return item.bit_count()


def fast(items):
    return tuple(map(int.bit_count, items))
