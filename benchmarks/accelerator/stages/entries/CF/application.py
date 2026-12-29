"""Reserve aligned storage for a photo viewer's oriented image pyramids."""


def label():
    return "Storage for rotated image previews at every zoom level"


def make(seed, n, k):
    # Height / width for eight export shapes, rounded to even pixel heights.
    ratios = ((1, 2), (9, 16), (2, 3), (3, 4), (1, 1), (4, 3), (3, 2), (16, 9))
    first = (seed - 1) * 8192
    records = []
    for i in range(n):
        shape = (173 * seed + 2053 * (i % k)) % 8192
        width = 320 + 4 * (shape // 8)
        numerator, denominator = ratios[shape % 8]
        height = 2 * ((width * numerator + denominator) // (2 * denominator))
        turns = (seed + i // 3) % 4
        if turns & 1:
            width, height = height, width
        records.append(b"%05dx%05d/%d frame-%013d" % (width, height, turns, first + i))
    return tuple(records)


def prepare(item):
    """Pack displayed width and height into the high and low 16 bits."""
    width, height = int(item[:5]), int(item[6:11])
    if item[12] & 1:  # ASCII quarter-turn digit
        width, height = height, width
    return (width << 16) | height


def finish(value):
    """Count 256-byte units, each holding up to 64 four-byte pixels in a row."""
    width, height = value >> 16, value & 65535
    units = 0
    while True:
        units += ((width + 63) // 64) * height
        if width == height == 1:
            return units * 256
        width = width // 2 or 1
        height = height // 2 or 1


def fast(items):
    sizes = {}
    result = []
    for item in items:
        x, y = item[:5], item[6:11]
        if item[12] & 1:
            x, y = y, x
        key = x + y
        size = sizes.get(key)
        if size is None:
            width, height = int(x), int(y)
            units = 0
            while width > 64:
                units += ((width + 63) // 64) * height
                width //= 2
                height = height // 2 or 1

            # Every remaining row occupies one unit. Sum the halved heights,
            # then add any levels that stay one row tall as the width shrinks.
            units += 2 * height - height.bit_count()
            if width > height:
                units += width.bit_length() - height.bit_length()
            size = units * 256
            sizes[key] = size
        result.append(size)
    return tuple(result)
