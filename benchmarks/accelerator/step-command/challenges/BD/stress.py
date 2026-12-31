"""Eight exact controls for rotating counters and delayed readings."""


def cases():
    horizon = 10**15
    forward = ((0, 1, 0, 0, 0), (0, 0, 1, 0, 0), (1, 0, 0, 0, 0))
    reverse = ((0, 0, 1, 0, 0), (1, 0, 0, 0, 0), (0, 1, 0, 0, 0))
    hold = ((1, 0, 0, 0, 0), (0, 1, 0, 0, 0), (0, 0, 1, 0, 0))

    # Capture a reading, post it to a total, then rotate and clear the register.
    stationary = ((1, 0, 0, 0, 0, 0), (0, 1, 0, 0, 0, 0), (0, 0, 1, 0, 0, 0))
    keep_total = (0, 0, 0, 0, 1, 0)
    posting = (
        stationary + ((1, 0, 0, 0, 0, 0), keep_total),
        stationary + ((0, 0, 0, 1, 0, 0), (0, 0, 0, 1, 1, 0)),
        ((0, 1, 0, 0, 0, 0), (0, 0, 1, 0, 0, 0), (1, 0, 0, 0, 0, 0),
         (0, 0, 0, 0, 0, 0), keep_total),
    )

    # Each triple adds 80 to the count. Its three prior counts are
    # the opening count, that count plus 108, and that count plus 63.
    triples = (horizon - 2) // 3
    opening = 7 + 80 * triples
    area = -4 + triples * (3 * 7 + 108 + 63) + 120 * triples * (triples - 1)
    area += 2 * opening + 108

    # Three phases per turn and three turns per return to the initial order.
    drift = ((horizon - 1) // 9) * (960000 - 450000 + 210003)
    cycles = (horizon - 3) // 9
    signed_total = 11 + cycles * 2 * (113 - 61 + 18) + 4 * 113 + 61 + 2 * 18

    return (
        (
            "oldreading",
            (8, -3, 21, 7),
            (forward + ((1, -1, 0, 1, 0),),),
            2,
            (21, 8, -3, 7 + 8 - 21),
        ),
        (
            "pending",
            (5, -7, 11, 17, -2),
            posting,
            5,
            (-7, 11, 5, -7, -2 + 5 - 7),
        ),
        (
            "upperedge",
            (5701, 8229, 13742, 378),
            (forward + ((1, 0, 0, 1, 0),),),
            3 * 333310640244824 + 1,
            (8229, 13742, 5701, 2**63 - 1),
        ),
        (
            "loweredge",
            (5000, 4463, 5537, -5808),
            (reverse + ((0, 0, -2, 1, 0),),),
            3 * 307445734561825 + 2,
            (4463, 5537, 5000, -(2**63)),
        ),
        (
            "backlog",
            (108, -45, 17, 7, -4),
            (((0, 1, 0, 0, 0, 0), (0, 0, 1, 0, 0, 0), (1, 0, 0, 0, 0, 0),
              (1, 0, 0, 1, 0, 0), (0, 0, 0, 1, 1, 0)),),
            horizon - 2,
            (17, 108, -45, opening + 63, area),
        ),
        (
            "drift",
            (41, -66, 23),
            (
                ((1, 0, 0, 960000), (0, 1, 0, 0), (0, 0, 1, 0)),
                ((1, 0, 0, 0), (0, 1, 0, -450000), (0, 0, 1, 0)),
                ((0, 1, 0, 0), (0, 0, 1, 210003), (1, 0, 0, 0)),
            ),
            horizon - 1,
            (41 + drift, -66 + drift, 23 + drift),
        ),
        (
            "signedscan",
            (113, -61, 18, 11),
            (
                hold + ((1, 0, 0, 1, 0),),
                hold + ((0, -2, 0, 1, 0),),
                forward + ((0, 0, 3, 1, 0),),
            ),
            horizon - 3,
            (18, 113, -61, signed_total),
        ),
        (
            "tworotors",
            (999999, -1000000, 135, 1, 133, 0, -9),
            (((0, 1, 0, 0, 0, 0, 0, 0),
              (0, 0, 1, 0, 0, 0, 0, 0),
              (1, 0, 0, 0, 0, 0, 0, 0),
              (0, 0, 0, 0, 0, 1, 0, 0),
              (0, 0, 0, 1, 0, 0, 0, 0),
              (0, 0, 0, 0, 1, 0, 0, 0),
              (1, 0, 0, -1, 0, 0, 1, 0)),),
            horizon,
            (-1000000, 135, 999999, 0, 1, 133, -9 + 999999 - 1),
        ),
    )
