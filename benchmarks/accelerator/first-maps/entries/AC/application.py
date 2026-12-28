"""Route park amenity inventory entries to district maintenance queues."""

from operator import itemgetter


def label():
    return "Maintenance district for each park amenity tag"


def unique(seed, n):
    kinds = ("BN", "TB", "LT", "SG", "RK", "FT", "SH", "BL")
    tags = []
    for i in range(n):
        # An odd stride visits the entire 30-bit tag space before repeating.
        code = (seed - 1 + 7919 * i) % (1 << 30)
        rest, district = divmod(code, 16)
        rest, park = divmod(rest, 64)
        serial, kind = divmod(rest, 8)
        tags.append(f"{chr(65 + district)}{park + 1:02d}-{kinds[kind]}-{serial + 1:06d}")
    return tuple(tags)


def convert(item):
    return item[0]


def fast(items):
    return tuple(map(itemgetter(0), items))
