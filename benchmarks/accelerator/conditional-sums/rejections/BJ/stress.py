"""Boundary cases for conditional prices on numbered positions."""


def cases():
    scale = 10**30
    return (
        (
            "ninth",
            "sum((unit*x*x*x*x*x*x*x*x*x if curve*x*x + slope*x + shift <= 0 "
            "else basic) for x in range(n))",
            dict(n=6, unit=2, curve=1, slope=-5, shift=4, basic=7),
        ),
        (
            "product",
            "sum((x*x*x*x*x if a*x*x + b*x + c <= 0 else 2) "
            "* (x*x*x*x if d*x*x + e*x + f > 0 else 1) for x in range(n))",
            dict(n=7, a=1, b=-5, c=4, d=1, e=-5, f=4),
        ),
        (
            "leading",
            "sum((charge - x if bend*x*x + slope*x + offset < 0 "
            "else -1000000 + x) for x in range(n))",
            dict(n=6, charge=1000000, bend=scale + 1, slope=0, offset=-scale),
        ),
        (
            "constant",
            "sum((credit if arc*x*x + tilt*x + floorval == 0 else x) for x in range(n))",
            dict(n=4, credit=-125, arc=scale, tilt=1, floorval=-scale - 1),
        ),
        (
            "credit",
            "sum((x - 4 if a*x*x + b*x + c >= 0 else -1000001) for x in range(n))",
            dict(n=5, a=-1, b=2, c=0),
        ),
        (
            "price",
            "sum((rate*x if qa*x*x + qb*x + qc != 0 else 0) for x in range(n))",
            dict(n=8, rate=1000001, qa=1, qb=-2, qc=1),
        ),
        (
            "negative",
            "sum((x + 3 if arc*x*x + rise*x + base > 0 else 1) for x in range(n))",
            dict(n=-1, arc=2, rise=-3, base=1),
        ),
        (
            "length",
            "sum((fee if a*x*x + b*x + c == 0 else 0) for x in range(n))",
            dict(n=10**15 + 1, fee=9, a=1, b=-3, c=2),
        ),
    )


def positive():
    return (
        (
            "eighth",
            "sum((unit*x*x*x*x*x*x*x*x if curve*x*x + slope*x + shift <= 0 "
            "else basic) for x in range(n))",
            dict(n=6, unit=2, curve=1, slope=-5, shift=4, basic=7),
            144722,
        ),
        (
            "boundary",
            "sum((charge - x if bend*x*x + slope*x + offset < 0 "
            "else -1000000 + x) for x in range(n))",
            dict(n=6, charge=1000000, bend=10**30, slope=0, offset=-(10**30)),
            -3999985,
        ),
    )
