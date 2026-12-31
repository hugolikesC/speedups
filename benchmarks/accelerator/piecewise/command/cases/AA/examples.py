"""Net print quotes and a count of distinct storage test patterns."""


def cases():
    # Quote each order size from one to 200000 sheets, in cents.
    sheets = ("+", "x", 1)
    gross = ("+", 1800, ("*", 37, sheets))
    setup_refund = ("if", ">=", 0, 1, -4999, 1800, 0)
    bulk_refund = ("if", ">=", 0, 1, -9999, ("*", 5, sheets), 0)
    # A sponsor covers the remaining 32 cents per sheet for 15000 to 16000.
    sponsor = ("if", "<=", 1, -30998, 14999 * 15999, ("*", 32, sheets), 0)
    net = ("-", ("-", gross, setup_refund), ("+", bulk_refund, sponsor))

    # Count ordered reads of eight distinct bytes below a ninth, final byte.
    # Skip a reserved page near the end of a one-petabyte address space.
    n = 10**15
    first = n - 65536
    last = first + 4095
    k = ("if", ">", 0, 1, -last, ("-", "x", 4096), "x")
    # Expand k(k-1)...(k-7) in Horner form. Small pools cancel to zero.
    ways = ("-", k, 28)
    for coefficient in (322, -1960, 6769, -13132, 13068, -5040):
        ways = ("+", ("*", k, ways), coefficient)
    reads = ("if", "<=", 1, -first-last, first * last, 0, ("*", k, ways))
    return (("printcredits", 200000, net), ("byteprobes", n, reads))
