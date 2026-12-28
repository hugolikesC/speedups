"""Count the illuminated cells in each cue for a studio light wall."""


def label():
    return "Lit cells per studio light wall cue"


def unique(seed, n):
    # Start from a seeded layout and toggle one cell between successive cues.
    layout = (seed * 0x555555555) % (1 << 36)
    return tuple(layout ^ i ^ (i >> 1) for i in range(n))


def convert(item):
    return item.bit_count()


def fast(items):
    return tuple(map(int.bit_count, items))
