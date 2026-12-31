"""Integer parameter checks for slot prices and seating capacities."""


def positive():
    return (
        (
            "prices",
            "sum((promo + x if curve*x*x + tilt*x + shift <= 0 else regular) "
            "for x in range(n))",
            dict(n=8, curve=1, tilt=-6, shift=5, promo=20, regular=30),
            205,
        ),
        (
            "seats",
            "sum(cap - (reserve if bend*x*x + drift*x + gap < 0 else 2*x) "
            "for x in range(n))",
            dict(n=2, bend=-(10**30), drift=0, gap=10**30, cap=1000000, reserve=1),
            1999998,
        ),
    )


def cases():
    (_, price, p, _), (_, seats, s, _) = positive()
    return (
        ("boolstop", price, dict(p, n=False)),
        ("boolcurve", price, dict(p, curve=True)),
        ("boolreserve", seats, dict(s, reserve=True)),
        ("floattilt", price, dict(p, tilt=-6.0)),
        ("textpromo", price, dict(p, promo="20")),
        ("nulldrift", seats, dict(s, drift=None)),
        ("underbend", seats, dict(s, bend=-(10**30) - 1)),
        ("overcap", seats, dict(s, cap=1000001)),
    )
