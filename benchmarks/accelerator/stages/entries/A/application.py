"""Locate the last complete block boundary in a set of partial file copies."""

from itertools import repeat as _repeat
from operator import and_ as _and


def label():
    return "Resume offsets for file copies in one MiB blocks"


def make(seed, n, k):
    if not n:
        return ()
    tail, first = divmod(seed, 8192)
    return tuple(((first + i % k) << 20) + tail + 100 * i for i in range(n))


def prepare(item):
    """Count the complete one-MiB blocks in a byte count."""
    return item >> 20


def finish(value):
    """Convert a count of complete blocks to the next byte offset."""
    return value << 20


def fast(items):
    # Byte counts through 10**15 fit in 50 bits. Retain bits 20 through 49.
    mask = (1 << 50) - (1 << 20)
    return tuple(map(_and, items, _repeat(mask)))
