"""Count published language tracks for each museum exhibit."""


def label():
    return "Museum audio guide language counts"


def unique(seed, n):
    # An odd stride visits every 32-bit publication mask before repeating.
    start = seed * 1_000_003
    return tuple((start + i * 10_000_019) % (1 << 32) for i in range(n))


def convert(item):
    return item.bit_count()


def fast(items):
    return tuple(map(int.bit_count, items))
