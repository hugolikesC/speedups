"""Prepare museum photograph keys from printable catalogue records."""

from itertools import repeat


_COLLECTIONS = (b"PA", b"TX", b"PR", b"PH", b"SC", b"DR", b"CE", b"DE")
_LIGHTS = (b"Diffuse", b"Raking Light", b"Ambient", b"Cross Polarized")
_VIEWS = (b"Front", b"Back", b"Left Edge", b"Right Edge",
          b"Top", b"Base", b"Detail", b"Corner Detail")


def label():
    return "Museum photograph archive keys"


def unique(seed, n):
    records = []
    for i in range(n):
        # The odd stride visits all 8192 serials once before repeating.
        code = 1_000_003 * seed + 104_729 * i
        code, serial = divmod(code, 8192)
        code, year = divmod(code, 64)
        code, view = divmod(code, len(_VIEWS))
        code, light = divmod(code, len(_LIGHTS))
        code, take = divmod(code, 8)
        collection = _COLLECTIONS[code % len(_COLLECTIONS)]
        records.append(b"%s.%04d.%04d|%s|%s|#%02d" % (
            collection, 1962 + year, serial + 1, _LIGHTS[light], _VIEWS[view], take + 1
        ))
    return tuple(records)


def convert(item):
    return (item.lower().replace(b".", b"-").replace(b" ", b"-")
            .replace(b"|", b"/").replace(b"#", b"t"))


def fast(items):
    n = len(items)
    if n < 2:
        return (convert(items[0]),) if n else ()

    table = bytes.maketrans(b"ABCDEFGHIJKLMNOPQRSTUVWXYZ. |#",
                            b"abcdefghijklmnopqrstuvwxyz--/t")
    if n >= 256:
        mid = n // 2
        sample = items[:16] + items[mid:mid + 16]
        distinct = len(set(sample))
        if distinct == 1 and items.count(items[0]) == n:
            return (items[0].translate(table),) * n
        if distinct <= 28:
            keys = dict.fromkeys(items)
            if len(keys) * 2 <= n:
                for key in keys:
                    keys[key] = key.translate(table)
                return tuple(map(keys.__getitem__, items))

    return tuple(map(bytes.translate, items, repeat(table)))
