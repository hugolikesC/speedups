"""Compare paint swatches with a fixed patina teal in an offline hobby store."""

from functools import cache
from math import isqrt
from random import Random


_TARGET = (64, 140, 144)


def label():
    return "Hobby store paint shade search"


def score(item):
    """Weighted squared distance using the three low RGB bytes."""
    dr = ((item >> 16) & 255) - _TARGET[0]
    dg = ((item >> 8) & 255) - _TARGET[1]
    db = (item & 255) - _TARGET[2]
    return dr * dr + 2 * dg * dg + db * db


def post(value):
    """A match badge from 0 to 100, with integral distance bands."""
    return max(0, 100 - isqrt(value))


def _rgb(r, g, b):
    return (r << 16) | (g << 8) | b


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def shuffle(items):
        for i in range(len(items) - 1, 0, -1):
            j = pick(i + 1)
            items[i], items[j] = items[j], items[i]

    def nearby(radius):
        return tuple(c + pick(2 * radius + 1) - radius for c in _TARGET)

    def paint():
        # Product filters include related paints and some contrasting colors.
        if pick(4):
            return _rgb(*nearby(45))
        return pick(1 << 24)

    staples = [_rgb(*_TARGET)] + [paint() for _ in range(31)]
    popular = [paint() for _ in range(144)]
    ordinary = []
    for _ in range(28):
        shuffle(popular)
        shelf = staples + popular[:80 + pick(33)]
        # Some colors have both a tin and a refill listed.
        variants = [shelf[pick(len(shelf))] for _ in range(4 + pick(9))]
        shelf.extend(variants)
        shelf.extend(paint() for _ in range(64 + pick(33)))
        shuffle(shelf)
        ordinary.append(((), tuple(shelf)))

    adverse = []
    for _ in range(28):
        shelf = staples[:4]
        for _ in range(14 + pick(7)):
            # A custom mixing chart shows one base and eleven tints or shades.
            r, g, b = nearby(60)
            tint = 255 if pick(2) else 0
            for step in range(12):
                fraction = 32 - step
                offset = step * tint + 16
                shelf.append(_rgb((r * fraction + offset) // 32,
                                  (g * fraction + offset) // 32,
                                  (b * fraction + offset) // 32))
        adverse.append(((), tuple(shelf)))
    return {"ordinary": ((), tuple(ordinary)), "adverse": ((), tuple(adverse))}


def _penalty(center, weight):
    return tuple(min(10_000, weight * (channel - center) ** 2)
                 for channel in range(256))


def special(payload):
    """Build bounded distance tables, then process complete shelves in order."""
    red = _penalty(_TARGET[0], 1)
    green = _penalty(_TARGET[1], 2)
    blue = _penalty(_TARGET[2], 1)
    # There are 2*d + 1 consecutive integers whose floor square root is d.
    badges = b"".join(bytes((100 - d,)) * (2 * d + 1) for d in range(100))
    badges += bytes(20_001)

    def badge(color):
        return badges[red[(color >> 16) & 255] + green[(color >> 8) & 255]
                      + blue[color & 255]]

    cached = cache(badge)
    misses = pause = delay = 0
    answers = []
    for _, items in payload[1]:
        if pause:
            answers.append(tuple(map(badge, items)))
            pause -= 1
            continue

        frame = tuple(map(cached, items))
        total = cached.cache_info().misses
        # Allow the first shelf to populate the cache. Later, sample less
        # frequently if most colors are new, retaining all existing entries.
        if answers and (total - misses) * 2 > len(items):
            delay = 2 * delay + 1
            pause = delay
        else:
            delay = 0
        misses = total
        answers.append(frame)
    return tuple(answers)
