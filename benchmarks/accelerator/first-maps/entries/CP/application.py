"""Locate waveform overview records for a batch of timeline markers."""

from operator import itemgetter


def label():
    return "Waveform overview byte offsets for edit markers"


def unique(seed, n):
    """Place one marker in each successive three-second source window."""
    start = (1009 * seed) % (1 << 30)
    window = 3 * 44100
    phase = (7919 * seed) % window
    return tuple(
        start + i * window + i * (phase + i * 541) % window
        for i in range(n)
    )


def convert(item):
    """Map a 44.1 kHz source frame to the overview of a 48 kHz project."""
    project_frame = (item * 48000 + 22050) // 44100
    column = project_frame // 480
    page, slot = divmod(column, 256)
    page_start = 64 + page * (32 + 256 * 8)
    return page_start + 32 + slot * 8


def fast(items):
    """Use source-frame bins and account for the intervening page headers."""
    n = len(items)
    if n >= 64 and len(set(items[:16] + items[-16:])) <= 12:
        # The sample only decides whether to try building a local index.
        offsets = dict.fromkeys(items)
        if len(offsets) == 1:
            return (convert(items[0]),) * n
        if 3 * len(offsets) <= n:
            for item in offsets:
                column = item // 441
                offsets[item] = 96 + 8 * column + 32 * (column >> 8)
            return itemgetter(*items)(offsets)
        del offsets

    result = []
    append = result.append
    for item in items:
        column = item // 441
        append(96 + 8 * column + 32 * (column >> 8))
    return tuple(result)
