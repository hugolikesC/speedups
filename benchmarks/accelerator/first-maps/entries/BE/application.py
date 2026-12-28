"""Translate four-byte layout style tags into renderer lookup keys."""

from struct import Struct


_FAMILIES = b"BCEFGHILMPRSTUVW"


def label():
    return "Pack layout style tags into numeric renderer keys"


def unique(seed, n):
    # A family letter and three hex digits distinguish 65,536 styles.
    # Any odd stride visits the entire space before repeating.
    stride = 2 * (seed + seed // 65536) + 1
    tags = []
    for i in range(n):
        code = (seed + i * stride) % 65536
        tags.append(b"%c%03X" % (_FAMILIES[code % 16], code // 16))
    return tuple(tags)


def convert(item):
    return int.from_bytes(item, "big")


def fast(items):
    n = len(items)
    if n < 4:
        return tuple(map(convert, items))
    first = items[0]
    if first == items[-1] and items.count(first) == n:
        return (convert(first),) * n
    return Struct(f">{n}I").unpack(b"".join(items))
