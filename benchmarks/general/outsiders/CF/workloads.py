"""Peak staging space for raster exports edited before processing."""

from operator import itemgetter
from random import Random


def label():
    return ("Staging space after patches to neighboring map tiles",
            "A short proof cycle for compressed masks and a large overview")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def raster(side, planes, percent):
        # One raw RGBA plane and one compressed source, in 4 KiB pages.
        raw = (side * side * 4 + 4095) // 4096
        return planes * raw, (percent * raw + 99) // 100

    def tile():
        side = (256, 512, 512, 1024)[draw(4)]
        return raster(side, 1 + draw(2), 12 + draw(44))

    cols, bands = 14, 13 + draw(4)
    originals = tuple(tile() for _ in range(cols * bands))
    patches = []
    for _ in range(6):
        width = 4 + draw(4)
        start = cols * draw(bands) + draw(cols - width + 1)
        for i in range(start, start + width):
            patches.append((i, tile()))

    count = 240 + draw(66)
    masks = tuple(raster(512, 1, 1 + draw(4)) for _ in range(count))
    overview = raster(4096, 2, 15 + draw(21))
    revisions = ((draw(count), raster(512, 2, 2 + draw(5))),
                 (count, raster(3072, 2, 15 + draw(21))))
    return {"ordinary": ("jobs", originals, tuple(patches)),
            "adverse": ("jobs", masks + (overview,), revisions)}


def _prefix(rows, ceiling):
    # Future scratch cannot outweigh both the storage already released
    # and the largest excess observed over the starting footprint.
    freed = extra = 0
    for last, (scratch, source) in enumerate(rows):
        excess = scratch - freed
        if excess > extra:
            extra = excess
        freed += source
        if freed + extra >= ceiling:
            break
    return last, extra, freed + extra


def special(payload):
    tag, initial, edits = payload
    if tag != "jobs":
        raise ValueError("expected a sequence of scratch and source sizes")
    if not initial:
        return (0,)
    rows = list(initial)
    footprint = sum(map(itemgetter(1), rows))
    ceiling = max(rows)[0]
    last, extra, bound = _prefix(rows, ceiling)
    answers = [footprint + extra]
    for index, replacement in edits:
        old = rows[index]
        if replacement != old:
            rows[index] = replacement
            scratch, source = replacement
            footprint += source - old[1]
            if scratch > ceiling:
                ceiling = scratch
            if index <= last or scratch > bound:
                last, extra, bound = _prefix(rows, ceiling)
        answers.append(footprint + extra)
    return tuple(answers)
