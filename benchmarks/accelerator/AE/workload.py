"""Preview the visible opacity change from a brush or eraser on a canvas layer."""

from functools import cache
from random import Random


_ERASE = 1 << 32
_SCALE = 255 ** 3
_STEP = 17 * _SCALE
_WIDTH = 16
_HEIGHT = 12


def label():
    return "Brush impact overlay on masked canvas layers"


def score(item):
    """Signed change in visible alpha, rounded to the nearest byte step."""
    tip = (item >> 24) & 255
    if not tip:
        return 0
    alpha = item & 255
    mask = (item >> 8) & 255
    opacity = (item >> 16) & 255
    delta = -alpha if item & _ERASE else 255 - alpha
    return (delta * tip * mask * opacity + _SCALE // 2) // _SCALE


def post(value):
    """Palette offsets from -15 for removal to 15 for addition."""
    return (value + 8) // 17


def _swatch(item):
    # A tip this faint cannot exceed the neutral band even at full opacity.
    tip = (item >> 24) & 255
    if tip <= 8:
        return 0
    delta = (0 if item & _ERASE else 255) - (item & 255)
    if -8 <= delta <= 8:
        return 0
    amount = delta * tip * ((item >> 8) & 255) * ((item >> 16) & 255)
    return (amount + _STEP // 2) // _STEP


def special(payload):
    """Keep one repeated view through interruptions and memoize final swatches."""
    _, frames = payload
    swatch = cache(_swatch)
    previous = parked = None
    result = saved = ()
    hits = bypass = 0
    answers = []
    for _, items in frames:
        if items == previous:
            # Only a view seen twice consecutively earns the extra slot.
            parked, saved = items, result
            bypass = 0
        elif items == parked:
            result = saved
            bypass = 0
        elif bypass:
            result = tuple(map(_swatch, items))
            bypass -= 1
        else:
            result = tuple(map(swatch, items))
            now = swatch.cache_info().hits
            if 16 * (now - hits) < len(items):
                bypass = 3
            hits = now
        previous = items
        answers.append(result)
    return tuple(answers)


def _cutout(draw):
    # Flat painted shapes under a rectangular mask with a feathered edge.
    ink = 90 + draw(140)
    corner = 2 + draw(4)
    edge = 10 + draw(5)
    pixels = []
    for y in range(_HEIGHT):
        for x in range(_WIDTH):
            if (x - 7) ** 2 + (y - 6) ** 2 <= 16:
                alpha = ink
            elif x >= corner and 2 <= y < 10:
                alpha = 255
            else:
                alpha = 0
            mask = 255 if x < edge else 128 if x == edge else 0
            pixels.append(alpha | (mask << 8))
    return tuple(pixels)


def _wash(stride, draw):
    # A grainy translucent wash under a mask fading toward the bottom.
    pixels = []
    for y in range(_HEIGHT):
        for x in range(stride):
            alpha = 12 + 80 * x // stride + draw(151)
            mask = 220 - 12 * y + draw(36)
            pixels.append(alpha | (mask << 8))
    return tuple(pixels)


def _preview(layer, stride, offset, opacity, erase, cx, cy, radius, pressure, soft):
    # Geometry is expressed in quarter-cell units. The editor supplies
    # the resulting tip coverage as a raw channel alongside layer samples.
    radius2 = radius * radius
    falloff = radius2 if soft else 6 * radius
    mode = (opacity << 16) | (_ERASE if erase else 0)
    items = []
    for y in range(_HEIGHT):
        dy2 = (4 * y + 2 - cy) ** 2
        for x in range(_WIDTH):
            inside = radius2 - dy2 - (4 * x + 2 - cx) ** 2
            tip = pressure * min(falloff, max(0, inside)) // falloff
            pixel = layer[y * stride + offset + x]
            items.append(mode | (tip << 24) | pixel)
    return (), tuple(items)


def _ordinary(draw):
    paper = _cutout(draw)
    opacity = 176 + draw(80)
    radius = 13 + draw(8)
    pressure = 128 + draw(128)
    cx, cy = 23 + draw(15), 18 + draw(12)
    frames = []
    for _ in range(4):
        # Inspect a fixed brush footprint, nudge it, then pause again.
        for pause in range(2):
            if pause:
                cx += -2 if draw(2) else 2
                cy += -1 if draw(2) else 1
            for _ in range(2 + draw(2)):
                frames.append(_preview(paper, _WIDTH, 0, opacity, False,
                                       cx, cy, radius, pressure, False))

        # Briefly try an eraser on a different textured detail layer.
        detail = _wash(_WIDTH, draw)
        mix = 120 + draw(136)
        for _ in range(2 + draw(2)):
            frames.append(_preview(detail, _WIDTH, 0, mix, True, 12 + draw(40),
                                   8 + draw(32), 18 + draw(8), 96 + draw(160), True))

    frames.append(_preview(paper, _WIDTH, 0, opacity, False, cx, cy, radius, pressure, False))
    return (), tuple(frames)


def _adverse(draw):
    # Pan a wide, soft tool over four washes while varying stylus pressure.
    frames = []
    for stroke in range(4):
        stride = _WIDTH + 14
        layer = _wash(stride, draw)
        opacity = 144 + draw(112)
        radius = 40 + draw(14)
        for step in range(8):
            frames.append(_preview(layer, stride, 2 * step, opacity, stroke % 2,
                                   28 + draw(9), 19 + draw(11), radius,
                                   96 + draw(160), True))
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    return {"ordinary": _ordinary(draw), "adverse": _adverse(draw)}
