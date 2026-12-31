"""Irregular prefixes followed by long runs of a repeated final step."""


def cases():
    # Every step fixes 5. The first two amplify the initial deviation.
    invert = ((-2, 15),)
    amplify = ((3, -10),)
    reset = ((0, 5),)
    yield "relay", (-13,), (invert, amplify) + (reset,) * 10, 240

    # The difference between the coordinates survives all three maps.
    expand = ((3, -4, 8), (2, -3, 8))
    shear = ((0, 2, -4), (-1, 3, -4))
    project = ((2, -2, 4), (1, -1, 4))
    yield "oblique", (8, -3), (expand, shear) + (project,) * 9, 235

    # The order of the first two steps determines the retained coordinate.
    take = ((1, 1, 0, 3), (0, 1, 0, 0), (0, 0, 1, 0))
    amend = ((1, 0, 0, 0), (0, 1, 1, -4), (0, 0, 1, 0))
    drain = ((1, 0, 0, 0), (0, 0, -1, 1), (0, 0, 0, 4))
    initial = (7, -4, 9)
    yield "forward", initial, (take, amend) + (drain,) * 12, 211
    yield "reverse", initial, (amend, take) + (drain,) * 12, 211

    # The first plateau ends when the schedule starts over.
    transfer = ((0, 1, 0, -2), (0, 0, 0, 5), (0, 0, 1, 0))
    reflect = ((-1, 0, 0, 6), (0, 1, 0, 0), (0, 0, 0, -1))
    balance = ((1, 0, 0, 0), (0, 1, 0, 0), (1, -1, 0, 1))
    yield "plateau", (10, -4, 8), (transfer, reflect) + (balance,) * 14, 255

    # The state repeats after three steps at a different phase.
    negate = ((-1, 0, 4), (0, -1, -10))
    swap = ((0, 1, 7), (1, 0, -7))
    undo = ((0, -1, -3), (-1, 0, -3))
    settle = ((1, -1, -5), (1, -1, -12))
    yield "echo", (7, 6), (negate, swap, undo) + (settle,) * 10, 250

    # Two large intermediate products feed a permanent third field.
    m = 1_000_000
    load = ((1, m, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0))
    scale = ((m, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0))
    collect = ((1, 0, 0, 0), (0, 1, 0, 0), (-m, 0, 1, 0))
    clear = ((0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 1, 0))
    yield "wide", (m - 1, -m, 23), (load, scale, collect) + (clear,) * 13, 227

    # Fifteen signed deviations travel one place per period. The last
    # field reports their leading difference after each transfer.
    target = (1, -2, 3, -4, 5, -6, 7, -8, 9, -10, 11, -12, 13, -14, 15, -16)
    signs = (-1, 1) * 8
    unit = tuple(tuple(int(i == j) for j in range(16)) for i in range(16))
    twist = tuple(tuple(signs[i] * x for x in unit[i]) + ((1 - signs[i]) * target[i],)
                  for i in range(16))
    shift = tuple(unit[i + 1] + (target[i] - target[i + 1],) for i in range(14))
    shift += ((0,) * 16 + (target[14],), unit[15] + (0,))
    report = tuple(row + (0,) for row in unit[:15])
    report += ((1, -1) + (0,) * 14 + (target[15] - target[0] + target[1],),)
    start = tuple(100 - i for i in range(16))
    yield "delay", start, (twist, shift) + (report,) * 8, 255
