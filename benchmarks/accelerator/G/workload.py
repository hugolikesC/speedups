"""Independent figure placements for a print layout preflight."""

from functools import cache
from random import Random


def label():
    return "Photo caption pagination"


def _lines(shape, stop=0):
    """Greedy wrap. A positive stop above one is a sufficient rejection count."""
    width = 16 + (shape & 31)
    words = shape >> 5
    free = width
    lines = 1
    while words > 0:
        size = words & 15
        if size > free:
            lines += 1
            if lines == stop:
                return lines
            free = width
        free -= size + 1  # Reserve the space before a possible next word.
        words >>= 4
    return lines


def score(item):
    """Signed points left below the photograph, six-point gap and caption."""
    room = item & 511
    photo = (item >> 9) & 511
    return room - photo - 6 - 12 * _lines(item >> 18)


def post(value):
    """Move the figure, leave the remainder blank, or start a paragraph."""
    if value < 0:
        return -1
    return value // 12 if value >= 24 else 0


def _place(item, measure=None):
    # Count available lines before measuring the caption. It needs at least one.
    budget = ((item & 511) - ((item >> 9) & 511) - 6) // 12
    if budget < 1:
        return -1
    shape = item >> 18
    used = _lines(shape, budget + 1) if measure is None else measure(shape)
    spare = budget - used
    if spare < 0:
        return -1
    return spare if spare >= 2 else 0


def special(payload):
    """Memoize placements and complete wraps within this job only."""
    _, frames = payload
    measure = cache(_lines)

    @cache
    def place(item):
        return _place(item, measure)

    replies = []
    hits = bypass = 0
    for _, items in frames:
        if bypass:
            replies.append(tuple(map(_place, items)))
            bypass -= 1
        else:
            replies.append(tuple(map(place, items)))
            # A full hit never consults the wrap cache, so hits are disjoint.
            now = place.cache_info().hits + measure.cache_info().hits
            if 8 * (now - hits) < len(items):
                bypass = 3
            hits = now
    return tuple(replies)


def _pack(panel):
    widths, columns, photo, room = panel
    encoded = 0
    for size in reversed(widths):
        encoded = (encoded << 4) | size
    return (encoded << 23) | ((columns - 16) << 18) | (photo << 9) | room


def _panel(rng, narrow=False):
    count = rng.randint(6, 10) if narrow else rng.randint(3, 9)
    columns = rng.randint(16, 24) if narrow else rng.choice((18, 22, 24, 28, 32, 36))
    lengths = (1, 2, 2, 3, 3, 4, 4, 5, 5, 5, 6, 6, 7, 8, 9, 10, 12, 15)
    widths = tuple(rng.choice(lengths) for _ in range(count))
    photo = rng.randrange(72, 361, 6)
    room = photo + (rng.randint(18, 90) if narrow else rng.randint(-12, 126))
    return widths, columns, photo, room


def _revision(rng, panel):
    if rng.randrange(4) == 0:
        return _panel(rng)
    widths, columns, photo, room = panel
    room += rng.choice((-24, -12, -6, 6, 12, 24))
    return widths, columns, photo, min(504, max(0, room))


def _editions(rng):
    # The same sequence of slots appears in several regional print editions.
    template = [_panel(rng) for _ in range(rng.randint(16, 22))]
    local = [None] * rng.randint(10, 12)

    def revise_local(edition):
        slot = rng.randrange(len(template))
        local[edition] = slot, _revision(rng, template[slot])

    for edition in range(len(local)):
        if rng.randrange(4):
            revise_local(edition)
    frames = []
    for revision in range(24):
        if revision:
            slot = rng.randrange(len(template))
            template[slot] = _revision(rng, template[slot])
            revise_local(rng.randrange(len(local)))
        items = []
        for override in local:
            for slot, panel in enumerate(template):
                if override is not None and override[0] == slot:
                    panel = override[1]
                items.append(_pack(panel))
        frames.append(((), tuple(items)))
    return (), tuple(frames)


def _submissions(rng):
    # Independently submitted photos have their own captions and tighter slots.
    frames = []
    for _ in range(24):
        batch = tuple(_pack(_panel(rng, narrow=True)) for _ in range(rng.randint(160, 250)))
        frames.append(((), batch))
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _editions(rng), "adverse": _submissions(rng)}
