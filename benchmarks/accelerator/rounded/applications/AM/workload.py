"""Storage in bytes for trial rows of an outdoor grandstand.

A ticketing simulator tests progressively wider rows. Each layout stores
a header, a record for each seat and two seat references for every possible
unordered two-seat booking. A partial seat adds no records.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Widths and seat pitch are in tenths of a millimetre.
    increment = rng.randint(1, 4)
    initial = rng.randint(45_000, 130_000)
    pitch = 10 * rng.randrange(450, 561, 5)
    header = rng.choice((32, 48, 64))
    record = rng.choice((24, 32, 40, 48))
    reference = rng.choice((8, 16))

    # Two references for each of y*(y-1)//2 pairs take
    # reference*y*y - reference*y bytes.
    c = (header, 0, record - reference, 0, 0, reference, 0, 0, 0, 0)
    return n, increment, initial, pitch, c


def direct(n, a, b, d, c):
    header, reference = c[0], c[5]
    record = c[2] + reference
    total = 0
    for layout in range(n):
        seats = (b + layout * a) // d
        pairs = seats * (seats - 1) // 2
        total += header + seats * record + pairs * (2 * reference)
    return total
