"""Convert tile fill colors to indices in a terminal preview palette."""

from binascii import unhexlify
from bisect import bisect_right


_LEVELS = (0, 95, 135, 175, 215, 255)
# Exclusive upper bounds of the six nearest-level intervals. Ties go down.
_LIMITS = (48, 116, 156, 196, 236, 256)


def label():
    return "Convert tile colors to terminal palette indices"


def make(seed, n, k):
    panel, offset = divmod(seed - 1, 1 << 24)
    start = offset * 0x475B8D
    rows = []
    for i in range(n):
        # An odd step traverses the entire 24-bit color space before repeating.
        color = (start + (i % k) * 0x31597B) & 0xFFFFFF
        text = f"{color:06x}" if i % 2 else f"{color:06X}"
        rows.append(f"panel {panel:02d} tile {i + 1:04d} fill #{text}".encode("ascii"))
    return tuple(rows)


def prepare(item):
    return item[-6:].decode("ascii").upper()


def _nearest(rgb):
    r, g, b = rgb
    i = bisect_right(_LIMITS, r)
    j = bisect_right(_LIMITS, g)
    k = bisect_right(_LIMITS, b)
    dr, dg, db = r - _LEVELS[i], g - _LEVELS[j], b - _LEVELS[k]
    cube_error = dr * dr + dg * dg + db * db

    # The nearest gray is the ramp entry closest to the mean channel.
    index = min(23, max(0, (r + g + b - 10) // 30))
    gray = 8 + 10 * index
    dr, dg, db = r - gray, g - gray, b - gray
    if dr * dr + dg * dg + db * db < cube_error:
        return 232 + index
    return 16 + 36 * i + 6 * j + k


def finish(value):
    return _nearest(unhexlify(value))


def _append_band(table, stop, level, channels, slot):
    # For a fixed palette level the score is linear in the channel sum.
    first = len(table)
    start = 256 * level * (2 * first - channels * level) - slot
    step = 512 * level
    table.extend(range(start, start + step * (stop - first), step))


def _tables():
    # The zero-level bands contribute only the base slot offset.
    width = _LIMITS[0]
    red, green, blue = [-16] * width, [0] * width, [0] * width
    for i in range(1, 6):
        stop, level = _LIMITS[i], _LEVELS[i]
        _append_band(red, stop, level, 1, 16 + 36 * i)
        _append_band(green, stop, level, 1, 6 * i)
        _append_band(blue, stop, level, 1, i)
    grays = []
    for i in range(24):
        stop = 40 + 30 * i if i < 23 else 766
        _append_band(grays, stop, 8 + 10 * i, 3, 232 + i)
    return red, green, blue, grays


def fast(items):
    slots = {}
    output = []
    # Defer setup for one actual conversion per nonconstant table band.
    remaining = 3 * 5 + 24
    red = green = blue = grays = ()
    for item in items:
        rgb = unhexlify(item[-6:])
        slot = slots.get(rgb)
        if not slot:
            if remaining:
                slot = _nearest(rgb)
                remaining -= 1
            else:
                if not red:
                    red, green, blue, grays = _tables()
                r, g, b = rgb
                cube = red[r] + green[g] + blue[b]
                gray = grays[r + g + b]
                # Larger score wins, with the smaller palette slot winning ties.
                slot = -max(cube, gray) & 255
            slots[rgb] = slot
        output.append(slot)
    return tuple(output)
