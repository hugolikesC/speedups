"""Shipping quotes with overlapping exclusions from a promotion."""


def cases():
    # Quote 1 through 200000 grams in thousandths of a cent.
    # Two fixed tariffs replace the promotion. Lockers win the overlap.
    grams = ("+", "x", 1)
    base = ("+", 300000, ("*", 100, grams))
    credit = ("if", "<=", 0, 1, -29999, ("+", 50000, ("*", 10, grams)), 0)
    depot = ("if", "<=", 1, -10998, 2999*7999, 349000, ("-", base, credit))
    locker = ("if", "<=", 1, -4998, 999*3999, 299000, depot)

    # Sweep release times x in nanoseconds since storage began.
    # Weekend and rush fees stack, but either blocks the 150 cent credit.
    day = 86_400_000_000_000
    start, last = 9*day, 11*day - 1
    before, end = 10*day + day//2 - 1, 11*day + day//4
    weekend = ("if", "<=", 1, -start-last, start*last, 1, 0)
    rush = ("if", ">", -1, before+end, -before*end, 1, 0)
    eligible = ("*", ("-", 1, weekend), ("-", 1, rush))
    extras = ("+", ("*", 175, weekend), ("*", 225, rush))
    shipping = ("-", ("+", 750, extras), ("*", 150, eligible))
    # Add 45 cents per day of storage. Divide the result by day for cents.
    scale = ("*", 86400, ("*", 1000, 1000000))
    release = ("+", ("*", scale, shipping), ("*", 45, "x"))
    return (("parcels", 200000, locker), ("release", 10**15, release))
