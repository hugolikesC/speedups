"""Fixed examples of affine assignments with overlapping sources and targets."""


def cases():
    """Return (label, source, names, expected rows) for each independent case."""
    return (
        (
            "quarterturn",
            "x, y = 80 - y, x + 3",
            ("x", "y"),
            ((0, -1, 80), (1, 0, 3)),
        ),
        (
            "staggered",
            "x = 80 - y\n"
            "y = x + 3",
            ("x", "y"),
            ((0, -1, 80), (0, -1, 83)),
        ),
        (
            "forked",
            "c += 7\n"
            "a, b, c = c, c, a\n"
            "c += b\n"
            "b *= -2\n"
            "a -= c",
            ("a", "b", "c"),
            ((-1, 0, 0, 0), (0, 0, -2, -14), (1, 0, 1, 7)),
        ),
        (
            "pivotturns",
            "x, y, dx, dy = x + dx, y + dy, 0 - dy, dx\n"
            "dx, dy = dy - 3, -2 * dx + 5\n"
            "x, y = y + dx, x - dy",
            ("dx", "x", "dy", "y"),
            (
                (1, 0, 0, 0, -3),
                (1, 0, 1, 1, -3),
                (0, 0, 2, 0, 5),
                (1, 1, -2, 0, -5),
            ),
        ),
        (
            "collapse",
            "due += credit + 8\n"
            "posted, credit = due, posted - credit\n"
            "due = 0\n"
            "credit, due, posted = credit + posted, posted - 8, due\n"
            "due -= credit",
            ("posted", "credit", "due"),
            ((0, 0, 0, 0), (1, 0, 1, 8), (-1, 1, 0, -8)),
        ),
        (
            "limits",
            "p, p_1 = p1 * (2500 * 400), -1000000\n"
            "p1, P = p_1 - p, p + P\n"
            "p_1 *= (9 - 3 * 3)\n"
            "p -= P",
            ("p", "p1", "p_1", "P"),
            (
                (0, 0, 0, -1, 0),
                (0, -1000000, 0, 0, -1000000),
                (0, 0, 0, 0, 0),
                (0, 1000000, 0, 1, 0),
            ),
        ),
        (
            "crossfeed",
            "take += 3\n"
            "give -= 2 * take\n"
            "held, spare = spare - held, held + spare\n"
            "bias *= -2\n"
            "give, take = take - give, give + bias\n"
            "held += take\n"
            "spare -= give\n"
            "take *= (2 - 5)\n"
            "give += give - bias\n"
            "bias, held, spare = held - spare, spare + bias, held\n"
            "take -= bias\n"
            "spare += take + give",
            ("take", "give", "held", "spare", "bias"),
            (
                (5, -3, 2, 0, 8, 15),
                (6, -2, 0, 0, 2, 18),
                (-3, 1, 1, 1, -2, -9),
                (9, -4, 1, 1, 8, 27),
                (1, 0, -2, 0, -2, 3),
            ),
        ),
        (
            "longcycle",
            "s9, s0, s1, s2, s3, s4, s5, s6, s7, s8 = "
            "s8 + 9, s9, s0 - 1, s1 + 2, s2 - 3, s3 + 4, "
            "s4 - 5, s5 + 6, s6 - 7, s7 + 8\n"
            "s8, s3, s0 = s0 - s8, s8 + s3, s3 - s0\n"
            "s9 += s0",
            ("s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8", "s9"),
            (
                (0, 0, 1, 0, 0, 0, 0, 0, 0, -1, -3),
                (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1),
                (0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 2),
                (0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 5),
                (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 4),
                (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, -5),
                (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 6),
                (0, 0, 0, 0, 0, 0, 1, 0, 0, 0, -7),
                (0, 0, 0, 0, 0, 0, 0, -1, 0, 1, -8),
                (0, 0, 1, 0, 0, 0, 0, 0, 1, -1, 6),
            ),
        ),
    )
