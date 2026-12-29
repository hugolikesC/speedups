"""Map addressed RGB pixels to the fixed entries of a terminal palette."""

from functools import cache as _cache
from itertools import repeat as _repeat
from operator import and_ as _and


_RGB = 0xFFFFFF
_LEVELS = (0, 95, 135, 175, 215, 255)


def label():
    return "Terminal palette indices for packed RGB pixels"


def make(seed, n, k):
    if not n:
        return ()
    first = (seed >> 24) << 13
    origin = (seed * 0x359BD1) & _RGB
    # An odd stride visits every 24-bit color before repeating.
    return tuple(((first + i) << 24) | ((origin + (i % k) * 0x479B35) & _RGB)
                 for i in range(n))


def prepare(item):
    return item & _RGB


def _coordinate(channel):
    # Midpoints go to the lower level. The first interval is wider.
    if channel < 48:
        return 0
    if channel <= 115:
        return 1
    return (channel - 36) // 40


def finish(value):
    r, g, b = value >> 16, (value >> 8) & 255, value & 255
    i, j, k = _coordinate(r), _coordinate(g), _coordinate(b)
    cube = 16 + 36 * i + 6 * j + k
    x, y, z = r - _LEVELS[i], g - _LEVELS[j], b - _LEVELS[k]
    distance = x * x + y * y + z * z
    if distance == 0:
        return cube

    # Round the mean to the nearest gray in 8, 18, ..., 238.
    shade = min(23, max(0, (r + g + b - 10) // 30))
    level = 8 + 10 * shade
    x, y, z = r - level, g - level, b - level
    return 232 + shade if x * x + y * y + z * z < distance else cube


def _costs(levels, channels, base, stride):
    """Minimum packed cost by channel sum, including the index contribution."""
    row = []
    for i, level in enumerate(levels):
        start = len(row)
        if i + 1 < len(levels):
            stop = channels * (level + levels[i + 1]) // 2 + 1
        else:
            stop = channels * 255 + 1
        # After dropping the common sum of squares, cost is linear in the sum.
        intercept = 256 * channels * level * level + base + i * stride
        drop = 512 * level
        if drop:
            row.extend(range(intercept - start * drop, intercept - stop * drop, -drop))
        else:
            row.extend([intercept] * (stop - start))
    return row


def fast(items):
    if not items:
        return ()
    # Defer building the four rows until enough different colors arrive.
    remaining = 64
    red = green = blue = gray = None

    @_cache
    def nearest(rgb):
        nonlocal remaining, red, green, blue, gray
        if red is None:
            if remaining:
                remaining -= 1
                return finish(rgb)
            red = _costs(_LEVELS, 1, 16, 36)
            green = _costs(_LEVELS, 1, 0, 6)
            blue = _costs(_LEVELS, 1, 0, 1)
            gray = _costs(range(8, 239, 10), 3, 232, 1)
        r, g, b = rgb >> 16, (rgb >> 8) & 255, rgb & 255
        cube = red[r] + green[g] + blue[b]
        neutral = gray[r + g + b]
        return (cube if cube < neutral else neutral) & 255

    return tuple(map(nearest, map(_and, items, _repeat(_RGB))))
