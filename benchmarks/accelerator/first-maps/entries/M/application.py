"""Export translucent design swatches as opaque web colors on white."""


def label():
    return "Flatten ARGB swatches onto white for CSS export"


def unique(seed, n):
    # Both the starting multiplier and the step are odd modulo 2**32.
    start = seed * 0x01010101
    step = 0x4B8D6329 + 2 * seed
    return tuple((start + i * step) & 0xFFFFFFFF for i in range(n))


def convert(item):
    """Blend the three straight color channels against white, then format."""
    alpha = (item >> 24) & 255
    red = (item >> 16) & 255
    green = (item >> 8) & 255
    blue = item & 255
    background = (255 - alpha) * 255 + 127
    red = (red * alpha + background) // 255
    green = (green * alpha + background) // 255
    blue = (blue * alpha + background) // 255
    return f"#{red:02x}{green:02x}{blue:02x}"


def fast(items):
    """Use separate 32-bit lanes for the three channels of each swatch."""
    n = len(items)
    if not n:
        return ()
    group = n >= 8 and items.count(items[n // 2]) > 1 and items.count(items[n // 3]) > 1
    work = dict.fromkeys(items) if group else items

    copies = 0x1_000001_000001  # shifts by 0, 24 and 48 bits
    lanes = 0x1_00000001_00000001  # shifts by 0, 32 and 64 bits
    mask = 255 * lanes
    base = (255 * 255 + 128) * lanes
    select = mask << 16

    labels = []
    for word in work:
        alpha = (word >> 24) & 255
        if alpha == 0:
            labels.append("#ffffff")
            continue
        if alpha == 255:
            rgb = word & 0xFFFFFF
        else:
            # Spread the distance from white. Each lane can be scaled
            # and rounded without a borrow or carry across lane boundaries.
            gap = ((~word & 0xFFFFFF) * copies) & mask
            scaled = ((base - gap * alpha) * 257) & select
            rgb = ((scaled * copies) >> 64) & 0xFFFFFF
        labels.append(f"#{rgb:06x}")

    if group:
        work.update(zip(work, labels))
        return tuple(map(work.__getitem__, items))
    return tuple(labels)
