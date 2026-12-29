"""Convert named RGB palette entries to packed BGR paint colors."""

import binascii
import itertools
import operator


def label():
    return "Convert named RGB swatches to packed BGR colors"


def make(seed, n, k):
    first = seed * 0x0B6CA9
    rows = []
    for i in range(n):
        # The odd increment visits every 24-bit color before repeating.
        rgb = (first + (i % k) * 0x3567AD) & 0xFFFFFF
        rows.append(f"#{rgb:06x} Sheet-{seed}-Swatch-{i + 1:04d}")
    return tuple(rows)


def prepare(item):
    return int(item[1:7], 16)


def finish(value):
    return ((value & 255) << 16) | (value & 0xFF00) | (value >> 16)


def fast(items):
    if not items:
        return ()
    digits = map(operator.itemgetter(slice(1, 7)), items)
    channels = map(binascii.unhexlify, digits)
    return tuple(map(int.from_bytes, channels, itertools.repeat("little")))
