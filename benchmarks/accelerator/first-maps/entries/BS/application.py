"""Convert museum display box dimensions from catalog inches to whole mm."""

_PARTS = ("", "1/8", "1/4", "3/8", "1/2", "5/8", "3/4", "7/8")


def label():
    return "Museum display box dimensions in millimeters"


def unique(seed, n):
    """Walk a grid of widths, heights and depths in eighths of an inch."""
    def inches(ticks):
        whole, part = divmod(ticks, 8)
        return f"{whole} {_PARTS[part]}" if part else str(whole)

    volume = 256 * 256 * 64
    slot = seed % volume
    # Advance on all axes. An odd stride visits the entire power-of-two grid.
    stride = 5 * 256 * 256 + 11 * 256 + 2 * (seed + seed // volume) + 1
    boxes = []
    for _ in range(n):
        plane, w = divmod(slot, 256)
        d, h = divmod(plane, 256)
        boxes.append(f"{inches(w + 64)} x {inches(h + 64)} x {inches(d + 8)}")
        slot = (slot + stride) % volume
    return tuple(boxes)


def convert(item):
    """Round each outside dimension up to the next whole millimeter."""
    result = []
    for side in item.split(" x "):
        whole, _, fraction = side.partition(" ")
        if fraction:
            num, den = map(int, fraction.split("/"))
        else:
            num, den = 0, 1
        # An inch is exactly 127/5 mm. Keep the rational value until rounding.
        numerator = (int(whole) * den + num) * 127
        divisor = 5 * den
        result.append(str((numerator + divisor - 1) // divisor))
    return " x ".join(result) + " mm"


def fast(items):
    """Share converted side lengths within this batch, across all three axes."""
    mm = {}
    result = []
    for item in items:
        w, h, d = item.split(" x ")
        if w not in mm or h not in mm or d not in mm:
            for side in (w, h, d):
                if side not in mm:
                    whole, _, fraction = side.partition(" ")
                    ticks = int(whole) * 8 + _PARTS.index(fraction)
                    mm[side] = str((127 * ticks + 39) // 40)
        result.append(f"{mm[w]} x {mm[h]} x {mm[d]} mm")
    return tuple(result)
