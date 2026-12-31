"""Flat rates multiplied by charges with excluded billing positions."""


def cases():
    # The first rate is always -7. The second test excludes the last
    # two positions because its polynomial is -(x-(n-2))*(x-(n-1)).
    n = 10**15
    closing = ("*", ("if", "==", 0, 0, 0, -7, 13),
               ("if", "!=", -1, 2*n - 3, -(n-2)*(n-1), 11, -5))
    closing_total = -7 * (11 * (n - 2) - 5 * 2)

    # The repeated root at zero waives exactly one charge. Zero is
    # never unequal to zero, so all other positions cost -8 times 3.
    m = 10**9
    opening = ("*", ("if", "==", 10**30, 0, 0, 0, -8),
               ("if", "!=", 0, 0, 0, 11, 3))
    opening_total = -24 * (m - 1)

    # x*(x-1) is nonnegative at every integer, including both roots.
    # The strict test excludes both ends of a central maintenance band
    # from the ordinary -5 rate. Inside the band the rate is 2.
    center = 10**14
    radius = 10**10 + 1
    size = 2*center + 1
    width = 2*radius + 1
    outage = ("*", ("if", ">=", 1, -1, 0, 6, -15),
              ("if", ">", 1, -2*center, center*center - radius*radius, -5, 2))
    outage_total = 6 * (2 * width - 5 * (size - width))

    return (
        ("closing", n, closing, closing_total),
        ("opening", m, opening, opening_total),
        ("outage", size, outage, outage_total),
    )
