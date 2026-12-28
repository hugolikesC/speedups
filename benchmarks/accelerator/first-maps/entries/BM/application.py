"""Route returned books to carts using fixed-width shelf locations."""


def label():
    return "Return cart letters from library shelf locations"


def unique(seed, n):
    per_zone = 64 * 8 * 64
    capacity = 16 * per_zone
    lap, offset = divmod(seed, capacity)
    start = offset * (per_zone + 1)
    # An odd stride visits each location once in this power-of-two space.
    stride = per_zone + 1 + 2 * (offset + lap)
    marks = []
    for i in range(n):
        location = (start + stride * i) % capacity
        location, slot = divmod(location, 64)
        location, shelf = divmod(location, 8)
        zone, bay = divmod(location, 64)
        letter = chr(ord("A") + zone)
        if (i + seed) % 3 == 0:
            letter = letter.lower()
        marks.append(f"{letter}{bay + 1:02d}-{shelf + 1:02d}-{slot + 1:02d}")
    return tuple(marks)


def convert(item):
    return item[0].upper()


def fast(items):
    # Each nine-character label contributes exactly one zone letter.
    return tuple("".join(items)[::9].upper())
