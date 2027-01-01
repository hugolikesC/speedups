"""Test local names in calculations for a repeating strip of labels.

Saved integers survive reassignment. Mutable settings remain shared, and
a discarded expression can still raise before its replacement runs.
"""


def offsets(n, pitch, step, start):
    """A direct sum with a fixed pitch serves as the control."""
    return sum((step * i + start) % pitch for i in range(n))


def resize(n, pitch, trim):
    """The old pitch, trimmed width and final pitch are three separate values."""
    step = pitch
    pitch = pitch - trim
    start = pitch
    pitch = pitch + 1
    return sum((step * i + start) % pitch for i in range(n))


def fixed(n, pitch):
    """The saved offset must survive a change to the stride on every label."""
    total = 0
    for i in range(n):
        stride = pitch - 1
        offset = stride
        stride = stride - 2
        total += (stride * i + offset) % pitch
    return total


def early_labels(n, pitch, limit):
    """The condition reads a saved slot after its source becomes a charge."""
    total = 0
    for i in range(n):
        value = 3 * i - 2
        value = value % pitch
        slot = value
        value = i + 1
        if slot < limit:
            total += value
    return total


def advancing(n, pitch, start):
    """Here the old position changes each time around the loop."""
    total = 0
    for i in range(n):
        before = start
        start = before + i + 1
        total += (2 * i + before) % pitch
    return total


def replaced(n, old, new):
    """The first assignment can fail even though its result is discarded."""
    total = 0
    for i in range(n):
        slot = (i - 1) % old
        slot = (i - 1) % new
        total += slot
    return total


def adjust(n, settings):
    """The setting changes even on an empty run or a later failure."""
    guide = settings
    step = guide[0]
    guide[0] = step - 1
    guide = guide[0]
    return sum((step * i + 1) % guide for i in range(n))


def cases():
    for n in (0, 1, 2, 8, 41, 119, 513):
        yield offsets, (n, 7), {"step": -3, "start": 4}
        yield resize, (n, 9, 3), {}
        yield early_labels, (n, 5), {"limit": 2}
        yield advancing, (n, 11, -2), {}
    for pitch in (3, 7, 8, 0, -3):
        yield fixed, (19, pitch), {}
    for pitch, trim in ((0, -4), (4, 5), (4, 8), (-3, -9)):
        yield resize, (17, pitch), {"trim": trim}
    for n, old, new in ((0, 0, 0), (1, 0, 7), (9, 7, 0), (11, 6, 4), (13, 3, -5)):
        yield replaced, (n, old, new), {}
    for n, width in ((0, 1), (0, 8), (6, 1), (7, 5), (10, -2), (8, 4.0)):
        yield adjust, (n,), {"settings": [width]}
