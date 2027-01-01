"""Search knitting charts for repeated stitches and possible copying errors.

Each swatch has plain knit (K) and purl (P) reference rows followed
by repeating ribs. Long runs let the same excerpt match at overlapping
positions. Each search pairs a real excerpt with a copy containing one
isolated stitch, a defect excluded by the paired stitches in every row.
"""

from random import Random


def generate(seed, count, length, terms):
    rng = Random(seed)
    width = 128
    reverse = bytes.maketrans(b"KP", b"PK")
    plain = (b"K" * width, b"P" * width)
    reference = b"knit " + plain[0] + b"\npurl " + plain[1] + b"\n"
    files = []
    ribs = []

    for number in range(1, count + 1):
        knit = rng.randrange(6, 23, 2)
        purl = rng.randrange(2, 9, 2)
        repeat = b"K" * knit + b"P" * purl
        face = (repeat * (width // len(repeat) + 1))[:width]
        back = face[::-1].translate(reverse)
        ribs.append((face, len(repeat)))

        header = f"swatch {number:05d} rib {knit}/{purl}\n".encode("ascii")
        rows = b"face " + face + b"\nback " + back + b"\n"
        chart = header + reference + rows * (length // len(rows) + 1)
        files.append(chart[:length])

    # The isolated stitch uniquely identifies its position in a miss.
    # Distinct length and position pairs therefore give distinct misses.
    choices = [(size, pos) for size in range(6, 97) for pos in range(2, size - 1)]
    words = []
    for j, (size, pos) in enumerate(rng.sample(choices, (terms + 1) // 2)):
        band = j % 6
        if band < 2:
            excerpt = plain[band][:size]
        else:
            row, period = rng.choice(ribs)
            # Put the reversal at the third knit stitch of a repeat.
            # The largest offset is 29, leaving room for 96 stitches.
            start = (2 - pos) % period
            excerpt = row[start:start + size]
        changed = excerpt[pos:pos + 1].translate(reverse)
        words.append(excerpt)
        words.append(excerpt[:pos] + changed + excerpt[pos + 1:])
    return tuple(files), tuple(words[:terms])
