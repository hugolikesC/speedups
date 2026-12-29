"""Fit rotated media into contact sheet cells without enlarging the image."""


def label():
    return "Contact sheet placement for rotated media"


def make(seed, n, k):
    """Produce distinct catalog slots carrying recurring display dimensions."""
    records = []
    for i in range(n):
        # An odd step visits every point of the 256 by 256 size grid.
        point = (2279 * seed + 25073 * (i % k)) & 65535
        width = 120 + 8 * (point >> 8)
        height = 120 + 8 * (point & 255)
        turns = (seed + i) & 3
        if turns & 1:
            width, height = height, width
        slot = ((seed >> 16) + i) & 16383
        records.append((width << 32) | (height << 16) | (turns << 14) | slot)
    return tuple(records)


def prepare(item):
    """Return the catalog's display-size token after applying rotation."""
    width = item >> 32
    height = (item >> 16) & 65535
    if item & 16384:
        width, height = height, width
    return f"{width}x{height}"


def finish(value):
    """Convert a display-size token into a centered 320 by 180 placement."""
    width, height = map(int, value.split("x"))
    if width > 320 or height > 180:
        if 9 * width >= 16 * height:
            height = max(1, 320 * height // width)
            width = 320
        else:
            width = max(1, 180 * width // height)
            height = 180
    return f"{width}x{height}+{(320 - width) // 2}+{(180 - height) // 2}"


def fast(items):
    """Read numeric headers directly and share equal fitted rectangles."""
    if not items:
        return ()
    by_header = {}
    by_height = [None] * 181
    by_width = [None] * 321
    result = []
    for item in items:
        header = item >> 14
        geometry = by_header.get(header)
        if geometry is None:
            w = header >> 18
            h = (header >> 2) & 65535
            if header & 1:
                w, h = h, w
            if w < 320 and h < 180:
                geometry = f"{w}x{h}+{(320 - w) // 2}+{(180 - h) // 2}"
            else:
                across, down = 180 * w, 320 * h
                if across >= down:
                    fitted = down // w or 1
                    geometry = by_height[fitted]
                    if geometry is None:
                        geometry = f"320x{fitted}+0+{(180 - fitted) // 2}"
                        by_height[fitted] = geometry
                else:
                    fitted = across // h or 1
                    geometry = by_width[fitted]
                    if geometry is None:
                        geometry = f"{fitted}x180+{(320 - fitted) // 2}+0"
                        by_width[fitted] = geometry
            by_header[header] = geometry
        result.append(geometry)
    return tuple(result)
