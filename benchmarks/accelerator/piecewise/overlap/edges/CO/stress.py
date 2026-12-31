"""Rate products on odd spans with vertices midway between billing slots."""


def cases():
    n = 10**15 - 1
    m = n // 2
    # The adjacent pairs {m,m+1} and {m-1,m} share just m.
    # At m-1, m and m+1 the products are 33, -77 and -14 respectively.
    shared = ("*",
              ("if", "<=", 1, -2*m - 1, m*(m + 1), -7, 3),
              ("if", "==", 1, 1 - 2*m, m*(m - 1), 11, 2))
    shared_total = 6*(n - 3) + 33 - 77 - 14

    h = 10**12
    # 8(x-h)(x-h-1)+1 reaches -1 at h+1/2 but is at least 1 on integers.
    # (x+3)(h-x) is positive on precisely the first h slots of this run.
    gap = ("*",
           ("if", "<", 8, -8*(2*h + 1), 8*h*(h + 1) + 1, 13, -5),
           ("if", ">", -1, h - 3, 3*h, 3, -4))
    gap_total = -15*h + 20*(h + 1)

    k = 2 * 10**14
    # Inclusive roots 0 and 2k-1 give [0,2k). Strict roots k and 3k+1
    # give [k+1,3k+1). The four runs nearly cancel, leaving -91.
    offset = ("*",
              ("if", ">=", -1, 2*k - 1, 0, 7, -7),
              ("if", "<", 1, -4*k - 1, k*(3*k + 1), 5, -3))
    offset_total = -21*(k + 1) + 35*(k - 1) - 35*(k + 1) + 21*k

    return (
        ("shared", n, shared, shared_total),
        ("gap", 2*h + 1, gap, gap_total),
        ("offset", 4*k + 1, offset, offset_total),
    )
