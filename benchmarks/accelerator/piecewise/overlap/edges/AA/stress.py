"""Repeated roots and empty integer regions in paired charges."""


def cases():
    n = 10**15
    r = n // 2
    # (x-r)^2 selects just r. No integer lies strictly between r and r+1.
    # The second charge stays at 5 even at the shared endpoint.
    gap = ("*", ("if", "<=", 1, -2*r, r*r, -7, 3),
                ("if", "<", 1, -2*r - 1, r*(r + 1), 11, 5))
    gap_total = (n - 1) * 3 * 5 - 7 * 5

    m = 10**15 - 1
    h = (m - 1) // 2
    # -(2x-m)^2 reaches zero only at h+1/2, leaving the first charge at -3.
    # (x-h)(m-x) is positive for the last h indices of 0 through 2h.
    half = ("*", ("if", ">=", -4, 4*m, -m*m, 17, -3),
                 ("if", ">", -1, h + m, -h*m, -5, 2))
    half_total = h * 15 - (h + 1) * 6

    length = 10**14 + 7
    t = length - 1
    # The first test excludes only t. The second polynomial increases from
    # 2-2t at t-1 to 1 at t. Both true sets are nonempty but disjoint.
    split = ("*", ("if", "!=", -1, 2*t, -t*t, -4, 9),
                  ("if", ">", 1, 0, 1 - t*t, 6, 3))
    split_total = -4 * 3 * t + 9 * 6

    return (
        ("gap", n, gap, gap_total),
        ("half", m, half, half_total),
        ("split", length, split, split_total),
    )
