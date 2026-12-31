"""Exact load histograms with uneven gaps and signed boundary changes."""


def cases():
    """Return eight independent schedules and their analytic answers."""
    stagger = (
        "stagger",
        31,
        ((17, 25, -11), (1, 23, 11), (24, 30, 7),
         (3, 9, -17), (9, 9, 1000000), (8, 17, 5)),
        ((-11, 1), (-6, 5), (-4, 1), (-1, 1), (0, 8),
         (7, 5), (11, 2), (16, 8)),
    )
    turn = (
        "turn",
        37,
        ((14, 37, 6), (0, 13, -9), (7, 13, 4), (13, 14, 6),
         (9, 28, 2), (13, 13, -1000000)),
        ((-9, 7), (-5, 2), (-3, 4), (6, 9), (8, 15)),
    )

    # Near cancellation leaves exactly two isolated ticks of full load.
    h = 10**15
    a, b = 2**48 + 19, h - 13
    edges = (
        "edges",
        h,
        ((b, h, -1), (a + 1, b - 1, 999999), (h, h, 1000000),
         (a, b, -1000000)),
        ((-1000000, 2), (-1, h - a - 2), (0, a)),
    )

    # Each of three levels recurs at eight times its previous width.
    loads = (-2, 999983, -1)
    unit = (8**16 - 1) // 7
    pulses = (
        "pulses",
        h,
        tuple((2 << i, 3 << i, loads[i % 3]) for i in reversed(range(48))),
        ((-2, unit), (-1, 4 * unit), (0, h - 7 * unit), (999983, 2 * unit)),
    )

    # The load at depth k alternates in sign with magnitude k squared.
    # Time spent there comes from a square gap on one side and a cubic
    # gap on the other. The innermost interval lasts exactly 37 ticks.
    count = 96
    stop = count**2 + count**3 + 37
    rows = []
    answer = [(0, 2)]
    for k in range(1, count + 1):
        sign = -1 if k % 2 else 1
        jump = sign * (k * k + (k - 1) ** 2)
        rows.append((k * k, stop - k**3, jump))
        width = 37 if k == count else 3 * k * k + 5 * k + 2
        answer.append((sign * k * k, width))
    nested = ("nested", stop, tuple(rows[::2] + rows[1::2][::-1]), tuple(sorted(answer)))

    # One tied changeover takes the load across both signed 32-bit limits.
    cut = 2**46 + 5
    peak = 2150 * 1000000
    repeats = ((cut, h, 1000000), (0, cut, -1000000)) * 2150
    rollover = (
        "rollover",
        h,
        repeats + ((cut - 3, cut, 1), (cut, cut + 101, -3)),
        ((-peak, cut - 3), (-peak + 1, 3), (peak - 3, 101), (peak, h - cut - 101)),
    )

    # Two differently partitioned cancellations leave no charged ticks.
    cuts = (0, 2, 13, 14, 39, 70, 71)
    parts = tuple((a, b, -91) for a, b in zip(cuts, cuts[1:]))
    erase = (
        "erase",
        71,
        parts + ((0, 71, 91), (2, 70, -3), (2, 13, 3), (13, 70, 3),
                 (14, 14, 1000000), (0, 71, 0)),
        ((0, 71),),
    )

    # Each pair of long suffixes creates a one-tick pulse and two idle ticks.
    levels = tuple((i + 1) * (-1 if i % 2 else 1) for i in range(40))
    starts = tuple((3 * i, 120, w) for i, w in enumerate(levels))
    offsets = tuple((3 * i + 1, 120, -w) for i, w in enumerate(levels))
    comb = (
        "comb",
        120,
        offsets[::-1] + starts,
        tuple(sorted([(0, 80)] + [(w, 1) for w in levels])),
    )
    return stagger, turn, edges, pulses, nested, rollover, erase, comb
