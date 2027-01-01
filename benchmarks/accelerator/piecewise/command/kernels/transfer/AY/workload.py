"""Waste in square millimetres when a label cutter switches print jobs."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    lanes = rng.randint(2, 5)
    width = rng.randint(20, 75)
    height = rng.randint(25, 140)
    gutter = rng.randint(2, 5)
    edge = rng.randint(4, 10)
    pitch = height + rng.randint(2, 6)
    web = 2 * edge + lanes * width + (lanes - 1) * gutter

    # Two printed rolls use the same feed pitch. The laser cuts shorter
    # labels on the second job, leaving more trim between rows.
    stock = ("*", web, pitch)
    first = ("*", lanes, ("*", width, height))
    second = ("*", lanes, ("*", width, height - rng.randint(2, 10)))

    # A sensor reports the splice in millimetres. It may be exactly on a cut.
    marker = rng.randrange(1, n - 1) * pitch
    if rng.randrange(2):
        marker += rng.randrange(1, pitch)

    # Reject only the row containing the splice. A marker on a cut belongs
    # to the row starting there. Subtract usable labels from gross stock.
    change = ("if", "<=", 0, pitch, -marker, 0, second)
    usable = ("if", "<=", 0, pitch, pitch - marker, first, change)
    return n, ("-", stock, usable)


def direct(n, expr):
    _, (_, web, pitch), usable = expr
    _, lanes, (_, width, height) = usable[5]
    new_height = usable[6][6][2][2]
    reject_row = -usable[6][4] // pitch
    scrap = 0
    for x in range(n):
        scrap += web * pitch
        if x < reject_row:
            scrap -= lanes * width * height
        elif x > reject_row:
            scrap -= lanes * width * new_height
    return scrap
