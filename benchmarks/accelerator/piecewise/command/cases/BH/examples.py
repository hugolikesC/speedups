"""Time tariffs for a hired test bench and an expanding storage archive."""


def cases():
    # Sample microdollars at each whole second against nanosecond logs.
    # Peak billing starts just after hour 12 and ends just before hour 36.
    ns = 10**9
    a, b = 43200 * ns + 1, 129600 * ns - 1
    price = ("if", "<=", ns * ns, -(a + b) * ns, a * b, 41000, 28000)
    late = ("if", ">", 0, ns, -172800 * ns, ("-", "x", 172800), 0)
    # During maintenance a credit replaces the usual per-second charge.
    start, end = 86400 * ns, 90000 * ns - 1
    bench = ("if", ">=", -ns * ns, (start + end) * ns, -start * end,
             -6000, ("+", price, late))

    # One byte arrives per nanosecond. Bill each stored copy in units
    # of 10**-26 dollars per byte per nanosecond, including the new byte.
    n = 10**15
    hour = 3600 * ns
    copies = ("if", ">=", -1, 2 * n, hour * hour - n * n, 3, 2)
    # The peak tariff overlaps the final hour of triple storage by one tick.
    centre = n - 2 * hour
    rate = ("if", "<", 1, -2 * centre, centre**2 - (hour + 1)**2, 5, 2)
    archive = ("*", ("+", "x", 1), ("*", copies, rate))

    return (("bench", 200000, bench), ("archive", n, archive))
