"""Analytic duration histograms for nested reservations."""


def cases():
    # Four concentric windows. The third restores zero before the fourth.
    rings = ((5, 9, 3), (1, 13, 4), (6, 8, -2), (3, 11, -7))
    # Two child windows hand off at ten while the parent remains active.
    handoff = ((10, 16, 4), (0, 20, -2), (6, 10, 2), (2, 18, 5),
               (10, 10, -1000000), (4, 10, -7), (10, 14, 2))

    horizon = 10**15
    depth = 4097
    # Expose one tick on the left and two on the right of each inner window.
    high = tuple((i, horizon - 2*i, 10**6) for i in range(depth))
    high_answer = tuple((k * 10**6, 3) for k in range(1, depth)) + (
        (depth * 10**6, horizon - 3*(depth-1)),
    )

    # Every pair restores zero on its interior. The two exposed sides of
    # the negative member have total width three times the spacing.
    spacing = 2147483647
    pairs = 2048
    pulses = tuple(((2*i+1)*spacing, horizon - (i+1)*spacing,
                    -10**6 if i % 2 == 0 else 10**6)
                   for i in range(2*pairs))
    negative = 3*pairs*spacing

    # Signed odd numbers have alternating prefix totals 1, -2, 3, -4, ...
    steps = 513
    staircase = tuple((0, steps-i, (2*i+1) * (-1 if i % 2 else 1))
                      for i in range(steps))
    levels = sorted(k if k % 2 else -k for k in range(steps+1))

    # Two separated nests have identical depths, with two and three ticks
    # respectively per depth. A constant reservation shifts every level.
    width = 256
    span = 8*width + 7
    islands = ((0, span, -width),) + tuple(
        event for i in range(width)
        for event in ((3*width+i, 6*width-2*i, 1), (i, 2*width-i, 1))
    )
    island_answer = ((-width, span - 5*width),) + tuple(
        (k-width, 5) for k in range(1, width+1)
    )

    # Duplicate bookings and a correction leave a unit load at each depth.
    count = 1536
    length = 2*count + 3
    copies = tuple((i, length-i, w) for w in (500000, -999999, 500000)
                   for i in range(1, count+1))
    copy_answer = tuple((k, 2) for k in range(count)) + ((count, 3),)

    return (
        ("rings", 14, rings, ((-3, 4), (-2, 2), (0, 4), (4, 4))),
        ("handoff", 20, handoff, ((-4, 2), (-2, 8), (3, 4), (7, 2), (9, 4))),
        ("telescope", horizon, high[1::2] + high[::2], high_answer),
        ("pulses", horizon, pulses[::-1], ((-10**6, negative), (0, horizon-negative))),
        ("staircase", steps+1, staircase, tuple((k, 1) for k in levels)),
        ("islands", span, islands, island_answer),
        ("copies", length, copies, copy_answer),
        ("zero", 0, ((0, 0, -7), (0, 0, 10**6)), ()),
    )
