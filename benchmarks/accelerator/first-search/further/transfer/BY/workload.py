"""Fixed-width drawing registers for buildings with similar floor plans.

An issue audit looks for a sheet's current and superseded references, then
checks the sheet number either in one building or across the estate. Each
building lists a sheet only once, so the previous revision is always absent.
"""

from random import Random


_DISCIPLINES = (
    (b"A", (b"FLOOR PLAN", b"PARTITION LAYOUT", b"STAIR PLAN", b"WALL SECTION")),
    (b"S", (b"FRAMING PLAN", b"SLAB REINFORCEMENT", b"BEAM LAYOUT", b"BEAM JOINT")),
    (b"M", (b"VENTILATION PLAN", b"PIPE ROUTES", b"PLANT ROOM", b"DUCT JOINT")),
    (b"E", (b"LIGHTING PLAN", b"SOCKET LAYOUT", b"CABLE TRAYS", b"PANEL DETAIL")),
)
_SCALES = (100, 50, 20, 10)


def generate(seed, count, length, terms):
    rng = Random(seed)
    files = []
    for building in rng.sample(range(1000, 10000), count):
        register = bytearray()
        for i in range((length + 63) // 64):
            level, slot = divmod(i, 16)
            discipline, detail = divmod(slot, 4)
            code, titles = _DISCIPLINES[discipline]
            revision = rng.randrange(1, 13)
            # Each 64-byte row includes its terminating newline.
            register.extend(
                b"B%04d/%s-%02d%02d.%02d   %-23s  L%02d  %c-%02d  1:%-3d  A%d\n"
                % (
                    building, code, level, detail + 1, revision, titles[detail],
                    level, rng.choice(b"ABCDEFGH"), rng.randrange(1, 21),
                    _SCALES[detail], rng.randrange(1, 4),
                )
            )
        files.append(bytes(register[:length]))

    rows = length // 64
    words = []
    for j, index in enumerate(rng.sample(range(count * rows), (terms + 2) // 3)):
        book, row = divmod(index, rows)
        start = 64 * row
        ref = files[book][start:start + 15]
        previous = ref[:-2] + b"%02d" % (int(ref[-2:]) - 1)
        stem = ref[:12] if j % 2 else ref[6:12]
        words.extend((ref, previous, stem))
    del words[terms:]
    rng.shuffle(words)
    return tuple(files), tuple(words)
