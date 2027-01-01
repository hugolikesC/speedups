"""Coincident cutovers from eighth-degree costs to fixed charges."""


def cases():
    # Eight factors switch at x=8. The first run has only eight samples.
    def factor(i):
        return ("if", "<", 0, 2, -15, ("+", "x", i), i - 10)

    short = factor(1)
    for i in range(2, 9):
        short = ("*", short, factor(i))

    square = ("*", "x", "x")
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)
    # Three tariffs all flatten at k, with the zero of the first test at
    # k-1 and the zeros of the next two at k. Only the final slot is flat.
    k = 199999
    base = ("if", "<=", 1, 1-k, 0, fourth, 11)
    scale = ("if", ">", -1, k-1, k, square, 7)
    rate = ("if", ">=", 0, 1, -k, -3, ("+", square, 1))
    last = ("*", base, ("*", scale, rate))

    # Both terms of each window expire together. A single fixed-price
    # slot separates the windows before the degree rises and falls again.
    def window(lo, hi):
        test = ("if", "<=", 1, -lo-hi, lo*hi)
        return ("-", test + (eighth, 21), test + (fourth, 8))

    n = 10**12 + 39
    mid = n // 2
    restart = ("+", window(1, mid-1), window(mid+1, n-4))

    # Adjacent integer roots end the variable rate for the last two slots.
    # Opposite signs and complementary tests select the same two indices.
    h = 10**15 - 1
    b, c = 1 - 2*h, h*(h-1)
    units = ("if", "==", 1, b, c, -5, fourth)
    price = ("if", "!=", -1, -b, -c, ("+", fourth, 13), 4)
    fee = ("if", "<", 0, 1, 1-h, square, 19)
    close = ("+", ("*", units, price), fee)
    return (("short", 19, short), ("last", 200000, last),
            ("restart", n, restart), ("close", h+1, close))
