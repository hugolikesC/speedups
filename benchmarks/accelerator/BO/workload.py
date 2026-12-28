"""Filter an urban photo collection and produce its thumbnail sort keys."""

from array import array
from operator import mul
from random import Random
from sys import byteorder


def label():
    return "Photo catalogue - city after dark"


def _selected(tags):
    # Architecture, bridge or skyline at dusk or night. Exclude interiors,
    # monochrome variants and duplicate exports from the colour collection.
    return 1 if tags & 7 and tags & 24 and not tags & 224 else 0


def _points(review):
    status = review >> 6
    if status == 3:
        return -1
    return (review & 63) + 20 * status


def score(item):
    if not _selected(item & 255):
        return -1
    return _points((item >> 8) & 255)


def post(value):
    """Zero hides a thumbnail. Positive bands sort from high to low."""
    return 0 if value < 0 else min(10, 1 + value // 10)


def _draw(rng, low, high):
    return low + int(rng.random() * (high - low + 1))


def _roll(rng, count):
    # Adjacent exposures of a scene share subject and lighting tags.
    items = []
    while len(items) < count:
        scene = _draw(rng, 0, 7) | (_draw(rng, 0, 3) << 3)
        if rng.random() < 0.08:
            scene |= 32
        for _ in range(min(count - len(items), _draw(rng, 2, 6))):
            tags = scene
            if rng.random() < 0.12:
                tags |= 64
            if rng.random() < 0.06:
                tags |= 128
            clarity = _draw(rng, 0, 63)
            status = (0, 0, 0, 0, 0, 1, 1, 2, 3)[_draw(rng, 0, 8)]
            items.append(tags | (clarity << 8) | (status << 14))
    return items


def _edit_selection(rng, items):
    size = _draw(rng, 1, 12)
    start = _draw(rng, 0, len(items) - size)
    selection = range(start, start + size)
    action = _draw(rng, 0, 2)
    if action == 0:
        # Toggle a tag on the lead thumbnail and apply the choice to its neighbours.
        flag = 1 << _draw(rng, 0, 7)
        desired = (items[start] ^ flag) & flag
        for i in selection:
            items[i] = (items[i] & ~flag) | desired
    elif action == 1:
        status = _draw(rng, 0, 3)
        for i in selection:
            items[i] = (items[i] & 0x3FFF) | (status << 14)
    else:
        # Updated previews can revise the clarity estimate by a few steps.
        for i in selection:
            old = (items[i] >> 8) & 63
            revised = min(63, max(0, old + _draw(rng, -5, 5)))
            items[i] = (items[i] & 0xC0FF) | (revised << 8)


def cases(seed):
    rng = Random(seed)
    items = _roll(rng, 12 * _draw(rng, 16, 21))
    ordinary = []
    for _ in range(_draw(rng, 24, 30)):
        if ordinary:
            _edit_selection(rng, items)
        ordinary.append(((), tuple(items)))

    adverse = []
    previous = ()
    for _ in range(_draw(rng, 24, 30)):
        count = 12 * _draw(rng, 13, 20)
        overlap = previous[-12:] if previous and rng.random() < 0.6 else ()
        page = overlap + tuple(_roll(rng, count - len(overlap)))
        adverse.append(((), page))
        previous = page
    return {"ordinary": ((), tuple(ordinary)), "adverse": ((), tuple(adverse))}


def _project(items, gate, bands):
    # Extract the two low bytes in bulk, accounting for native storage order.
    try:
        words = array("H", items)
    except (OverflowError, ValueError):
        return tuple(gate[x & 255] * bands[(x >> 8) & 255] for x in items)
    stride = words.itemsize
    raw = words.tobytes()
    lo, hi = (0, 1) if byteorder == "little" else (stride - 1, stride - 2)
    visible = raw[lo::stride].translate(gate)
    values = raw[hi::stride].translate(bands)
    return tuple(map(mul, visible, values))


def special(payload):
    """Apply the two small lookup tables to the changed part of each frame."""
    _, frames = payload
    gate = bytes(map(_selected, range(256)))
    bands = bytes(post(_points(r)) for r in range(256))
    results = []
    previous = answer = ()
    for _, items in frames:
        if items != previous:
            n, old_n = len(items), len(previous)
            limit = min(n, old_n)
            left = right = 0
            # Retain only whole blocks that compare equal, from either end.
            while left + 32 <= limit and items[left:left + 32] == previous[left:left + 32]:
                left += 32
            while left + right + 32 <= limit:
                if items[n - right - 32:n - right] != previous[old_n - right - 32:old_n - right]:
                    break
                right += 32
            middle = _project(items[left:n - right], gate, bands)
            answer = answer[:left] + middle + answer[old_n - right:]
            previous = items
        results.append(answer)
    return tuple(results)
