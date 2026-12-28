"""Turn museum photo metadata into centered thumbnail crop instructions."""

from math import gcd


def label():
    return "Museum photo crop plans for gallery thumbnails"


def unique(seed, n):
    sensors = (b"6000x4000", b"4032x3024", b"8256x5504",
               b"3456x5184", b"3025x4033", b"2272x1704")
    turns = (b"0", b"90", b"180", b"270")
    tiles = (b"800x800", b"960x540", b"800x600", b"400x500", b"1200x400")
    rows = []
    for i in range(n):
        shoot = i // 24
        source = sensors[(seed + shoot) % len(sensors)]
        turn = turns[(seed + i + shoot) % len(turns)]
        tile = tiles[(seed + i // 8) % len(tiles)]
        serial = (seed - 1) * 10000 + i + 1
        rows.append(b"plate-%d.tif %b %b %b" % (serial, source, turn, tile))
    return tuple(rows)


def convert(item):
    name, source, angle, tile = item.split(b" ")
    width, height = map(int, source.split(b"x"))
    if angle in (b"90", b"270"):
        width, height = height, width

    tw, th = map(int, tile.split(b"x"))
    divisor = gcd(tw, th)
    dx, dy = tw // divisor, th // divisor
    scale = min(width // dx, height // dy)
    crop_w, crop_h = scale * dx, scale * dy
    left = (width - crop_w) // 2
    top = (height - crop_h) // 2
    return b"%b rotate=%b crop=%d,%d,%d,%d resize=%b" % (
        name, angle, left, top, crop_w, crop_h, tile
    )


def fast(items):
    if len(items) < 2:
        return tuple(map(convert, items))
    plans = dict.fromkeys(items)
    if len(plans) == 1:
        return (convert(items[0]),) * len(items)

    # Only the leading filename varies between photos with identical geometry.
    suffixes = {}
    for item in plans:
        name, _, geometry = item.partition(b" ")
        suffix = suffixes.get(geometry)
        if suffix is None:
            plan = convert(item)
            suffixes[geometry] = plan[len(name):]
            plans[item] = plan
        else:
            plans[item] = name + suffix

    if len(plans) == len(items):
        return tuple(plans.values())
    return tuple(map(plans.__getitem__, items))
