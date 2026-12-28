"""Verified uniform batches over a job-local catalog of immutable records."""

from operator import itemgetter
from random import Random


def _transform(tag):
    if tag == "kits":
        return sum
    if tag == "rgb":
        return bytes.hex
    if tag == "notices":
        return " ".join
    raise ValueError(tag)


def direct(payload):
    tag, records, batches = payload
    apply = _transform(tag)
    get = records.__getitem__
    return tuple(tuple(map(apply, map(get, row))) for row in batches)


def strong(payload):
    tag, records, batches = payload
    table = tuple(map(_transform(tag), records))
    # itemgetter returns an unwrapped value for exactly one index.
    return tuple(itemgetter(*row)(table) if len(row) >= 2
                 else (table[row[0]],) if row else () for row in batches)


def optimized(payload):
    tag, records, batches = payload
    table = tuple(map(_transform(tag), records))
    out = []
    for row in batches:
        n = len(row)
        if not n:
            out.append(())
            continue
        first = row[0]
        if first == row[-1] == row[n // 2] and row.count(first) == n:
            out.append((table[first],) * n)
        else:
            out.append(itemgetter(*row)(table))
    return tuple(out)


def label():
    return ("Kit weights for warehouse packing waves",
            "Hex colors for rows of an indexed banded design",
            "Transit notices for batches of subscribers",
            "Hex colors for a detailed image with a common border")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Packed kits are grouped by model, with occasional mixed cartons.
    models = tuple(tuple(10 + pick(800) for _ in range(4 + pick(7)))
                   for _ in range(32))
    waves = []
    for _ in range(48):
        n = 128 + pick(97)
        code = pick(len(models))
        if pick(12) == 0:
            waves.append((code,) * (n // 2) + ((code + 1) % len(models),) * (n - n // 2))
        else:
            waves.append((code,) * n)

    # Each accent line has a contrasting inset. Detailed lines have dense texture.
    palette = tuple(bytes((pick(256), pick(256), pick(256))) for _ in range(64))
    bands = []
    detail = []
    width = 192 + pick(33)
    for i in range(40):
        color = pick(len(palette))
        if i % 11 == 0:
            edge = 1 + pick(width // 3)
            inset = (color + 1 + pick(63)) % 64
            bands.append((color,) * edge + (inset,) * (width - 2 * edge) + (color,) * edge)
        else:
            bands.append((color,) * width)
        pixels = [1 + pick(63) for _ in range(width - 2)]
        # A center divider in the lower panels matches the outer border.
        if i >= 20:
            pixels[width // 2 - 1] = 0
        detail.append((0, *pixels, 0))

    # Recipients on the same route usually receive the same service update.
    updates = tuple(("Line", str(i + 1), "delay", str(1 + pick(20)), "min")
                    for i in range(36))
    lists = []
    for i in range(len(updates)):
        n = 160 + pick(129)
        if i % 13 == 0:
            lists.append(tuple(pick(len(updates)) for _ in range(n)))
        else:
            lists.append((i,) * n)

    return {"first": ("kits", models, tuple(waves)),
            "second": ("rgb", palette, tuple(bands)),
            "third": ("notices", updates, tuple(lists)),
            "adverse": ("rgb", palette, tuple(detail))}
