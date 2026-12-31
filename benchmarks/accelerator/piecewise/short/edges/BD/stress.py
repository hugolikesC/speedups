"""Two-slot charges with several independent thresholds."""


def cases():
    # 11 - 7 - 4 = 0, then -3 + 5 + 2 = 4.
    rebates = ("+",
               ("+", ("if", "<", 0, 1, -1, 11, -3),
                     ("if", "<=", 1, 0, 0, -7, 5)),
               ("if", ">", 0, 2, -1, 2, ("-", "x", 4)))

    # 13 - 5 - 11 = -3, then -17 + 29 - 10 = 2.
    h = 10**30
    margins = ("+",
               ("if", "<", h, 1 - h, -1, 13, -17),
               ("+", ("if", "==", h, -1, 1 - h, 29, -5),
                     ("if", "!=", 0, h, 1 - h, ("-", "x", 11), 99)))

    # 4*7 + 2*(5-1) = 36, then 1*8 - 6*(5-256) = 1514.
    base = ("+", 1, "x")
    square = ("*", base, base)
    fourth = ("*", square, square)
    bundles = ("+",
               ("*", ("if", "<", 0, 2, -1, 4, 1),
                     ("if", "==", 1, -1, 0, ("+", 7, "x"), -5)),
               ("*", ("if", ">", 1, 0, 0, -6, 2),
                     ("-", 5, ("*", fourth, fourth))))

    return (("rebates", rebates, 4), ("margins", margins, -1), ("bundles", bundles, 1550))
