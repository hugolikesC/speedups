"""Exact load histograms that distinguish opposite sign conventions."""


def cases():
    h = 10**15
    first = ((7, 10, 2), (2, 8, -7), (4, 7, 3))

    # Reverse the short timeline, invert every sign, stretch each tick
    # and leave the unused ticks as equal margins.
    scale, idle = divmod(h, 11)
    margin = idle // 2
    reflected = tuple((margin + (11 - b) * scale, margin + (11 - a) * scale, -w)
                      for a, b, w in first)

    # At depth d, alternating odd increments sum to -d for odd d
    # and +d for even d. Only the innermost level spans three ticks.
    layers = 97
    length = 2 * layers + 1
    nested = tuple((i, length - i, (2 * i + 1) * (1 if i % 2 else -1))
                   for i in range(layers - 1, -1, -1))
    levels = tuple(sorted((-d if d % 2 else d, 3 if d == layers else 2)
                          for d in range(1, layers + 1)))

    # Nine positive bookings persist throughout. The middle three
    # fifths add 81 debits and 21 credits of one million units each.
    fifth = h // 5
    lots = (((fifth, 4 * fifth, -1000000),) * 81
            + ((0, h, 1000000),) * 9
            + ((fifth, 4 * fifth, 1000000),) * 21)
    split = 2**48 + 1

    return (
        ("withdrawal", 11, first,
         ((-7, 2), (-5, 1), (-4, 3), (0, 3), (2, 2))),
        ("neutral", 8,
         ((4, 6, 9), (8, 8, -1000000), (0, 6, -3), (0, 0, 1000000)),
         ((-3, 4), (0, 2), (6, 2))),
        ("handoff", 14,
         ((9, 14, -5), (4, 9, 4), (0, 4, -5), (4, 9, -9),
          (6, 8, 5), (6, 8, -5), (4, 4, 1000000), (0, 14, 0)),
         ((-5, 14),)),
        ("residual", h,
         ((h - 1, h, 999998), (0, h, -999999), (split, h - 1, 999997),
          (0, split, 1000000)),
         ((-2, h - split - 1), (-1, 1), (1, split))),
        ("bookings", h, lots, ((-51000000, 3 * fifth), (9000000, 2 * fifth))),
        ("nested", length, nested, levels),
        ("plateau", h,
         ((h - 7, h, -999996), (17, h - 11, 4), (0, 1, 9),
          (1, h, -4), (h - 11, h - 7, 6)),
         ((-1000000, 7), (-4, 16), (0, h - 28), (2, 4), (9, 1))),
        ("reflection", h, reflected,
         ((-2, 2 * scale), (0, 3 * scale + idle), (4, 3 * scale),
          (5, scale), (7, 2 * scale))),
    )
