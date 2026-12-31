"""Eight exact staircase profiles for signed scheduling loads."""


def cases():
    horizon = 10**15

    # Hand bills. The first has a tied handover and the second crosses zero.
    relay = ((7, 9, 3), (1, 10, 2), (7, 7, -1000000),
             (9, 10, -1), (5, 7, 1), (3, 7, 3))
    rebate = ((0, 12, -6), (2, 10, 4), (4, 8, 2), (5, 7, 3))

    # The steps start k ticks apart and end 2k ticks apart. Shuffle the
    # nesting order by multiplication modulo the number of levels.
    count = 127
    cuts = tuple(i * (i + 1) // 2 for i in range(count))
    terraces = tuple((cut, horizon - 2*cut, 7)
                     for cut in (cuts[(31*i) % count] for i in range(count)))
    terrace_bill = tuple((7*k, 3*k) for k in range(1, count))
    terrace_bill += ((7*count, horizon - 3*cuts[-1]),)

    stride = 1 << 43
    descent = tuple((horizon - k*stride, horizon, -1) for k in range(1, 98))
    descent_bill = tuple((level, stride) for level in range(-97, 0))
    descent_bill += ((0, horizon - 97*stride),)

    # One job replaces another at every interior boundary of the plateau.
    pipeline = tuple((i, i + 7, 4) for i in range(89))
    pipeline_bill = tuple((4*k, 2) for k in range(1, 7)) + ((28, 83),)

    # Both sides of the changeover exceed the signed 32-bit range.
    unit = horizon // 8
    base = 2148 * 1000000
    rollover = ((0, 4*unit, 1000000),) * 2148
    rollover += ((4*unit, horizon, -1000000),) * 2148
    rollover += tuple((j*unit, horizon - j*unit, 1) for j in (3, 1, 2))
    rollover_bill = tuple((start + j, unit) for start in (-base, base) for j in range(4))

    # Two separated flights traverse the same levels in opposite orders.
    edges = (0, 1, 3, 6, 10, 15, 21, 28)
    landings = tuple((a, b, i-3) for i, (a, b) in enumerate(zip(edges, edges[1:])))
    landings += tuple((39+a, 39+b, 3-i)
                      for i, (a, b) in enumerate(zip(edges, edges[1:])))
    landing_bill = tuple((w, 19 if w == 0 else 8) for w in range(-3, 4))

    # Every credit expires a tick before its matching reservation.
    notches = tuple((i, horizon-31+i, i+1) for i in range(32))
    notches += tuple((i, horizon-32+i, -i-1) for i in range(31, -1, -1))
    notch_bill = ((0, horizon-32),) + tuple((w, 1) for w in range(1, 33))

    return (
        ("relay", 12, relay, ((0, 3), (1, 1), (2, 2), (5, 4), (6, 2))),
        ("rebate", 12, rebate, ((-6, 4), (-2, 4), (0, 2), (3, 2))),
        ("terraces", horizon, terraces, terrace_bill),
        ("descent", horizon, descent, descent_bill),
        ("pipeline", 95, pipeline, pipeline_bill),
        ("rollover", horizon, rollover, rollover_bill),
        ("landings", 67, landings, landing_bill),
        ("notches", horizon, notches, notch_bill),
    )
