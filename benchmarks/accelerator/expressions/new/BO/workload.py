"""Paper saved by moving studio print sizes from cut sheets to roll stock."""

from random import Random


# Finished width, finished height, current sheet width and height in mm.
_FORMATS = (
    (102, 152, 127, 178),
    (127, 178, 152, 203),
    (152, 203, 178, 254),
    (203, 254, 216, 279),
    (254, 305, 279, 356),
    (305, 457, 330, 483),
    (406, 508, 432, 559),
    (594, 841, 610, 914),
)
_COPIES = (1, 1, 1, 2, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32)
_WEB = (127, 152, 178, 216, 254, 305, 330, 432, 508, 610, 914, 152, 216, 305, 432, 610)
_EDGE_LOSS = (4, 6, 7, 8, 10, 12, 15, 19)


def _saving():
    copies = ("col", 0, 0)
    height = ("col", 0, 2)
    sheet_area = ("col", 0, 3)
    web = ("col", 1, 0)
    grammage = ("col", 1, 3)
    leader = ("col", 2, 0)
    trailer = ("col", 2, 1)
    gap = ("col", 2, 3)

    # Three millimetres of bleed along each edge. No gap after the last print.
    images = ("*", copies, ("+", height, 6))
    gaps = ("*", ("-", copies, 1), gap)
    feed = ("+", ("+", leader, trailer), ("+", images, gaps))
    difference = ("-", ("*", copies, sheet_area), ("*", web, feed))
    return "*", difference, grammage


def generate(seed, n):
    """Return runs, stock records, feed trials and the paper comparison."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 print runs")
    # Integer draws index fixed tables of sizes eight and sixteen.
    bits = Random(seed).getrandbits
    jobs = []
    for _ in range(n):
        width, height, sx, sy = _FORMATS[bits(3)]
        jobs.append((_COPIES[bits(4)], width, height, sx * sy))

    ntrials = (n + 7) // 8
    finishes = min(4, ntrials)
    rolls = []
    for i in range((n + 3) // 4):
        finish = i % finishes
        web = _WEB[bits(4)]
        capacity = web - _EDGE_LOSS[bits(3)] - 6
        grammage = 170 + 25 * finish + 10 * bits(2)
        rolls.append((web, finish, capacity, grammage))

    trials = []
    for i in range(ntrials):
        finish = i % finishes
        # Stiffer surfaces need more material to load and separate prints.
        leader = 12 + 4 * finish + bits(4)
        trailer = 8 + 2 * finish + bits(3)
        gap = 1 + finish + bits(2)
        trials.append((leader, trailer, finish, gap))

    tables = tuple(jobs), tuple(rolls), tuple(trials)
    edges = ((0, 1, "<=", 2), (1, 1, "==", 2))
    return tables, edges, 1, _saving()
