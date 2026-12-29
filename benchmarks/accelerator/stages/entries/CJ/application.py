"""Fit oriented media into 320 by 180 contact sheet cells."""


def label():
    return "Contact sheet layout for rotated media"


def make(seed, n, k):
    """Pack an asset number, quarter turns, width and height into decimal fields."""
    records = []
    for i in range(n):
        asset = 1 + ((seed - 1) * 8192 + i) % 999_999
        # Permute the grid of cropped frame sizes with an odd stride.
        variant = (seed * 73_739 + (i % k) * 7919) % (1 << 18)
        turns = variant >> 16
        width = 160 + 16 * (variant % 256)
        height = 96 + 8 * ((variant >> 8) % 256)
        records.append(asset * 1_000_000_000 + turns * 100_000_000
                       + width * 10_000 + height)
    return tuple(records)


def prepare(item):
    """Export the nine ASCII digits of the geometry field, including zeros."""
    return b"%09d" % (item % 1_000_000_000)


def _geometry(w, h):
    return b"%dx%d+%d+%d" % (w, h, (320 - w) // 2, (180 - h) // 2)


def finish(value):
    """Produce a centered width x height + left + top placement."""
    w, h = int(value[1:5]), int(value[5:])
    if value[0] in b"13":
        w, h = h, w
    if w > 320 and 9 * w >= 16 * h:
        h = max(1, (320 * h + w // 2) // w)
        w = 320
    elif h > 180:
        w = max(1, (180 * w + h // 2) // h)
        h = 180
    return _geometry(w, h)


def fast(items):
    """Share rotation parity and the edges of the cell within this batch."""
    layouts = {}
    by_height = {}
    by_width = {}
    result = []
    for item in items:
        # Drop the asset number and half turns, retaining parity and dimensions.
        key = item % 200_000_000
        placement = layouts.get(key)
        if placement is None:
            if key >= 100_000_000:
                h, w = divmod(key - 100_000_000, 10_000)
            else:
                w, h = divmod(key, 10_000)

            # Every resized frame touches either both sides or top and bottom.
            if w <= 320 and h <= 180:
                placement = _geometry(w, h)
            elif 9 * w >= 16 * h:
                h = (320 * h + w // 2) // w or 1
                placement = by_height.get(h)
                if placement is None:
                    placement = b"320x%d+0+%d" % (h, (180 - h) // 2)
                    by_height[h] = placement
            else:
                w = (180 * w + h // 2) // h or 1
                placement = by_width.get(w)
                if placement is None:
                    placement = b"%dx180+%d+0" % (w, (320 - w) // 2)
                    by_width[w] = placement
            layouts[key] = placement
        result.append(placement)
    return tuple(result)
