"""Plan the yield of rectangular stickers on a sheet cut into straight bands."""

from functools import cache


# Tenths of a millimetre. One extra gutter at the outside cancels the
# trailing gutter included in the pitch of the last sticker on each axis.
_WIDTH = 4100
_HEIGHT = 2870
_GAP = 20


def label():
    return "Sticker sheet yield with mixed rotations"


def unique(seed, n):
    """Sample the million width and height pairs by a coprime stride."""
    block, offset = divmod(seed, 1_000_000)
    start = offset * 36_251 + block
    stride = 27_317 + 10 * block
    codes = ((start + i * stride) % 1_000_000 for i in range(n))
    return tuple((150 + c // 1000) * 10_000 + 150 + c % 1000 for c in codes)


def convert(item):
    """Try each possible number of tall bands, filling the rest with short ones."""
    width, height = divmod(item, 10_000)
    if width > height:
        width, height = height, width
    short, tall = width + _GAP, height + _GAP
    x, y = _WIDTH + _GAP, _HEIGHT + _GAP
    best = 0
    for across, depth in ((x, y), (y, x)):
        upright, turned = across // short, across // tall
        for rows in range(depth // tall + 1):
            remaining = depth - rows * tall
            count = rows * upright + (remaining // short) * turned
            if count > best:
                best = count
    return best


def fast(items):
    """Search only mixtures whose fractional capacity can improve a real layout."""
    x, y = _WIDTH + _GAP, _HEIGHT + _GAP

    def fit(item):
        w, h = divmod(item, 10_000)
        if w > h:
            w, h = h, w
        w += _GAP
        h += _GAP
        xw, xh = x // w, x // h
        yw, yh = y // w, y // h
        best = max(xw * yh, xh * yw)
        if w == h:
            return best

        for depth, a, b in ((y, xw, xh), (x, yw, yh)):
            # Both orientations must occur to improve the best uniform grid.
            limit = (depth - w) // h
            slope = a * w - b * h
            rows, step = (limit, -1) if slope > 0 else (1, 1)
            # Allow a fractional last short band to bound the remaining choices.
            required = (best + 1) * w - b * depth
            while 1 <= rows <= limit and rows * slope >= required:
                count = rows * a + ((depth - rows * h) // w) * b
                if count > best:
                    best = count
                    required = (best + 1) * w - b * depth
                rows += step
        return best

    if len(items) < 2:
        return tuple(map(fit, items))
    return tuple(map(cache(fit), items))
