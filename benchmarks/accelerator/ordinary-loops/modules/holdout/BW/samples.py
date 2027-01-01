"""A module helper can have the same name and body as several local helpers."""


def cases():
    stairs = b"""def ascent(n):
    def rise(k):
        s = 0
        for i in range(k):
            s += i + 1
        return s
    return rise(n)

def rise(k):
    s = 0
    for i in range(k):
        s += i + 1
    return s

def descent(n):
    def rise(k):
        s = 0
        for i in range(k):
            s += i + 1
        return s
    return -rise(n)
"""
    parcels = b"""def boxed(n, tare):
    def grams(n):
        mass = tare
        for j in range(n):
            mass += 5 * j + 10
        return mass
    return grams(n)

def loose(n):
    def grams(n):
        mass = 0
        for j in range(n):
            mass += 5 * j + 10
        return mass
    return grams(n)

""" + b"# Standard packing allowances in grams.\n" * 140 + b"""def grams(
    n,
):
    mass = 12
    for j in range(n):
        mass += 5 * j + 10
    return mass"""

    travel = b"""def toll(n):
    amount = 0
    for mile in range(n):
        amount += 2 * mile + 3
    return amount

def outward(n):
    def toll(n):
        return 3 * n
    return toll(n)

""" + b"# Rate table for the return journey.\n" * 150 + b"""def homeward(n):
    def toll(n):
        amount = 0
        for mile in range(n):
            amount += 2 * mile + 3
        return amount
    return toll(n)
"""
    travel = travel.replace(b"\n", b"\r\n")

    stock = b"""def full_bins(n):
    def units(k):
        return k * 12
    return units(n)

def samples(n):
    def units(k):
        return k * 2
    return units(n)

def units(k):
    total = 0
    for i in range(k):
        total += 12 - i
    return total

bin_size = 12
"""
    return (
        (stairs, 2, "rise"),
        (stairs, 9, "rise"),
        (stairs, 16, "rise"),
        (parcels, 2, "grams"),
        (parcels, 10, "grams"),
        (parcels, 157, "grams"),
        (travel, 1, "toll"),
        (travel, 8, "toll"),
        (travel, 163, "toll"),
        (stock, 11, "units"),
    )
