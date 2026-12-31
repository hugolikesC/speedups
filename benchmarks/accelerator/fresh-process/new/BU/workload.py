"""Generate a byte-limited notebook of forest canopy transects."""

from random import Random


_TERRAIN = (b"ridge", b"slope", b"valley", b"saddle", b"terrace")
_NOTES = (b"dry litter", b"fallen limb", b"wet moss", b"exposed roots",
          b"rock ledge", b"trail crossing", b"soft ground")


def _marks(rng, points, cover):
    # Adjacent observations can stay under the same crown or opening.
    covered = rng.randrange(100) < cover
    marks = bytearray()
    for _ in range(points):
        if rng.randrange(4) == 0:
            covered = rng.randrange(100) < cover
        if rng.randrange(50) == 0:
            marks.append(63)  # ?
        else:
            marks.append(67 if covered else 71)  # C or G
    return bytes(marks)


def _pattern(rng):
    if rng.randrange(3):
        return rng.choice((b"C", b"G")) * rng.randint(1, 5)
    return rng.choice((b"CG", b"GC", b"CGC", b"GCG", b"?"))


def _request(rng, lines, plots, n):
    scope = rng.randrange(10)
    if scope < 4:
        left, right = rng.choice(lines)
        return left, right, _pattern(rng)
    if scope < 9:
        first = rng.randrange(len(plots))
        extra = 0 if scope < 7 else rng.randint(1, 5)
        last = min(first + extra, len(plots) - 1)
        left, right = plots[first][0], plots[last][1]
    else:
        left, right = 0, n
        if rng.randrange(3) == 0:
            return left, right, rng.choice(plots)[2]

    if rng.randrange(2):
        word = _pattern(rng)
    else:
        word = rng.choice(_NOTES if rng.randrange(3) else _TERRAIN)
    return left, right, word


def generate(seed, n, q):
    rng = Random(seed)
    journal = bytearray()
    lines, plots = [], []
    sector = rng.choice((b"nw", b"ne", b"sw", b"se"))
    serial = rng.randrange(1000, 5000)
    while len(journal) < n:
        start = len(journal)
        code = b"%s-%04d" % (sector, serial)
        serial += 1
        terrain = rng.choice(_TERRAIN)
        cover = rng.randint(25, 90)
        points = rng.choice((20, 25, 30, 40))
        for number in range(1, rng.randint(3, 7) + 1):
            marks = _marks(rng, points, cover)
            line = b"%s t%02d %s %s %s\n" % (code, number, terrain, marks, rng.choice(_NOTES))
            left = len(journal)
            journal.extend(line[:n - left])
            lines.append((left, len(journal)))
            if len(journal) == n:
                break
        plots.append((start, len(journal), code))
    requests = tuple(_request(rng, lines, plots, n) for _ in range(q))
    return bytes(journal), requests
