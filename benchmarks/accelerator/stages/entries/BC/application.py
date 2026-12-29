"""Frame sort keys for a video editor's cue list."""

from itertools import repeat as _repeat
from operator import floordiv as _floordiv


_ID_BITS = 16
_FRAME_MS = 40


def label():
    return "Sort keys for a 25 fps video cue list"


def make(seed, n, k):
    if not n:
        return ()
    # Import cues sampled at 60 Hz. Different cues can share a sample time.
    origin = (65_537 * seed) % (1 << 30)
    return tuple(
        ((origin + 1000 * (i % k) // 60) << _ID_BITS) | i
        for i in range(n)
    )


def prepare(item):
    """Extract the cue time in whole milliseconds above the low ID bits."""
    return item >> _ID_BITS


def finish(value):
    """Return the zero-based frame containing this millisecond."""
    return value // _FRAME_MS


def fast(items):
    units_per_frame = _FRAME_MS << _ID_BITS
    return tuple(map(_floordiv, items, _repeat(units_per_frame)))
