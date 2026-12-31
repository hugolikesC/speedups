"""Integer controls for quadratics that nearly touch zero."""


def cases():
    h = 10**15
    x = "x"

    # Positive and increasing, with vertex to the left of the first index.
    offset = h - 1
    convex_up = ("if", ">", 1, 2 * offset, offset * offset + 1,
                 ("+", ("*", 2, x), 1), -5)

    # Positive and decreasing, with vertex just past the last index.
    n = h - 1
    split = n // 2
    convex_down = ("if", "<=", 1, 1 - 2 * n, n * (n - 1) + 1,
                   1000000, ("if", "<", 0, 1, -split, 6, -4))

    # Negative and increasing. The decreasing linear test includes its tie.
    m = h - 2
    last = m // 3
    concave_up = ("if", ">=", -1, 2 * m, -m * m - 1,
                  -1000000, ("if", ">=", 0, -1, last, x, 0))

    # Negative and decreasing. The selected charge is a difference of cubes.
    length = h - 3
    cube_step = ("+", ("*", ("*", 3, x), ("+", x, 1)), 1)
    concave_down = ("if", "!=", -1, -2 * length - 1, -length * (length + 1) - 1,
                    cube_step, 13)

    # Raising a valley by one changes its discriminant from 1 to -3.
    r = h // 2 - 1
    square = ("*", x, x)
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)
    valley = ("-",
              ("if", "<=", 1, -2 * r - 1, r * (r + 1), eighth, 0),
              ("if", "<=", 1, -2 * r - 1, r * (r + 1) + 1, eighth, 0))

    # The first peak stays below zero. The second just touches it.
    peak = h - 10
    crest = ("*",
             ("if", "<", -1, 2 * peak, -peak * peak - 1, ("-", 11, x), 0),
             ("if", ">=", -1, 2 * peak, -peak * peak, ("+", 11, x), 0))

    # Strict roots on either side of the same positive integer.
    count = h - 8
    hit = h - 21
    sliver = ("if", ">", 1, 0, 1 - hit * hit,
              ("if", ">", -1, 0, hit * hit + 1, 97, -3), 5)

    flat = ("if", "==", 0, 0, 0, ("if", "<", -(10**30), 0, -1, -27, 1), 13)
    return (
        ("convexup", h, convex_up, h * h),
        ("convexdown", n, convex_down, 6 * split - 4 * (n - split)),
        ("concaveup", m, concave_up, last * (last + 1) // 2),
        ("concavedown", length, concave_down, length**3),
        ("valley", h - 4, valley, r**8 + (r + 1)**8),
        ("crest", h - 5, crest, 121 - peak * peak),
        ("sliver", count, sliver, 5 * hit + 97 - 3 * (count - hit - 1)),
        ("flat", 1, flat, -27),
    )
