"""Incorrect coefficient types in two ordinary eight-slot price schedules."""


def positive():
    return (
        (
            "discount",
            "sum((promo + x if a*x*x + b*x + c <= 0 else regular) for x in range(n))",
            dict(n=8, promo=10, regular=25, a=1, b=-7, c=10),
            154,
        ),
        (
            "loading",
            "sum(fee + (rush if a*x*x + b*x + c < 0 else (gate if d*x*x + e*x + f == 0 else 0)) for x in range(n))",
            dict(n=8, fee=5, rush=4, gate=2, a=1, b=-8, c=12, d=-1, e=7, f=0),
            56,
        ),
    )


def cases():
    discount, loading = positive()
    sale, prices = discount[1:3]
    dock, charges = loading[1:3]
    return (
        ("boollead", sale, dict(prices, a=True)),
        ("floatlinear", sale, dict(prices, b=-7.0)),
        ("digittext", sale, dict(prices, c="10")),
        ("listconstant", sale, dict(prices, c=[10])),
        ("fractionlead", dock, dict(charges, d=-1.5)),
        ("tuplelinear", dock, dict(charges, e=(7,))),
        ("nullconstant", dock, dict(charges, f=None)),
        ("boolzero", dock, dict(charges, f=False)),
    )
