"""Eight fixed affine schedules with independently derived integer answers."""

from math import comb


def _cascade():
    # Only the first phase passes old counters down the chain. All sixteen
    # phases post an adjustment to the first counter, totalling -8.
    state = tuple((-1) ** i * (i + 1) for i in range(16))
    schedule = tuple(
        tuple(
            tuple(int(j == i or (phase == 0 and j + 1 == i)) for j in range(16))
            + (adjustment if i == 0 else 0,)
            for i in range(16)
        )
        for phase, adjustment in enumerate(state)
    )
    ticks = 10**15
    periods = ticks // 16
    expected = tuple(
        sum(comb(periods, k) * state[i - k] for k in range(i + 1))
        - 8 * comb(periods, i + 1)
        for i in range(16)
    )
    return "cascade", state, schedule, ticks, expected


def cases():
    edge = 2**48
    horizon = 10**15
    pairs = (horizon - 1) // 2
    triples = horizon // 3
    blocks = (horizon - 2) // 4
    return (
        (
            "tinytransfer",
            (5, -3),
            (
                ((0, 1, 7), (1, 0, -4)),
                ((1, -1, 6), (0, 2, -2)),
                ((0, 0, 11), (0, 0, -5)),
            ),
            2,
            (9, 0),
        ),
        (
            "tinydrift",
            (-2, 5, -4),
            (
                ((0, 1, 0, 3), (1, 0, 0, -2), (1, 0, 1, 4)),
                ((0, 1, 0, 7), (1, 0, 0, -1), (0, -1, 1, 6)),
            ),
            5,
            (12, 6, 32),
        ),
        (
            "positivelimit",
            (-1, -123),
            (
                ((0, 1, 15), (1, 0, -37)),
                ((0, 1, 32805), (1, 0, -10)),
            ),
            2 * edge,
            (2**63 - 1, 5 * edge - 123),
        ),
        (
            "negativelimit",
            (32695,),
            (
                ((-1, -73),),
                ((1, 1000),),
                ((-1, 33695),),
            ),
            3 * (edge - 1) + 1,
            (-(2**63),),
        ),
        (
            "doublepost",
            (-6, 13),
            (
                ((1, 0, 7), (0, 1, -2)),
                ((1, 0, 0), (4, 1, 1)),
                ((1, 0, -2), (0, 1, 9)),
            ),
            horizon,
            (1 + 5 * triples, 11 + 12 * triples + 20 * comb(triples, 2)),
        ),
        (
            "delayedtotal",
            (13, -4, 8),
            (
                ((1, 0, 0, -7), (1, 1, 0, 2), (0, 1, 1, -5)),
                ((1, 0, 0, 4), (0, 1, 0, 9), (0, 0, 1, 6)),
            ),
            horizon - 1,
            (
                6 - 3 * pairs,
                11 + 21 * pairs - 3 * comb(pairs, 2),
                -1 + 21 * pairs + 21 * comb(pairs, 2) - 3 * comb(pairs, 3),
            ),
        ),
        (
            "longreset",
            (7, -4, 19, 2),
            (
                ((1, 0, 0, 0, 4), (1, 1, 0, 0, 0),
                 (0, 0, 1, 0, 2), (0, 1, 0, 1, 0)),
                ((1, 0, 0, 0, 0), (0, 1, 0, 0, -1),
                 (0, 2, 0, 0, 3), (0, 0, 1, 1, 4)),
                ((1, 0, 0, 0, 0), (0, 1, 0, 0, 0),
                 (0, 0, 0, 0, 7), (0, 0, 0, 1, -3)),
                ((1, 0, 0, 0, -4), (-1, 1, 0, 0, 5),
                 (0, 0, 1, 0, -10), (1, -1, 0, 1, -4)),
            ),
            horizon - 2,
            (11, 2, 9, blocks + 23),
        ),
        _cascade(),
    )
