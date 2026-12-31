"""Synthetic hourly charges with one contract violation per negative case."""


def _peak():
    return dict(n=10, base=12, a=1, b=-9, c=14)


def _standby():
    return dict(n=8, rate=20, reserve=9, p=-1, q=7, r=-10)


def cases():
    missing = _standby()
    del missing["reserve"]
    return (
        (
            "renamed",
            "sum((base + j if a*j*j + b*j + c <= 0 else base) for j in range(n))",
            _peak(),
        ),
        (
            "slope",
            "sum((base + x if a*x*x + b*base + c <= 0 else base) for x in range(n))",
            _peak(),
        ),
        (
            "nested",
            "sum((base + x if a*x*x + b*x + c <= 0 else base) for x in range(n) for j in range(n))",
            _peak(),
        ),
        (
            "guard",
            "sum((base + x if a*x*x + b*x + c <= 0 else base) for x in range(n) if x)",
            _peak(),
        ),
        (
            "shifted",
            "sum((rate - x if p*x*x + q*x + r > 0 else reserve) for x in range(n + 1))",
            _standby(),
        ),
        (
            "missing",
            "sum((rate - x if p*x*x + q*x + r > 0 else reserve) for x in range(n))",
            missing,
        ),
        (
            "unused",
            "sum((rate - x if p*x*x + q*x + r > 0 else reserve) for x in range(n))",
            dict(_standby(), shift=2),
        ),
        (
            "boolean",
            "sum((rate - x if p*x*x + q*x + r > 0 else reserve) for x in range(n))",
            dict(_standby(), rate=True),
        ),
    )


def positive():
    return (
        (
            "peak",
            "sum((base + x if a*x*x + b*x + c <= 0 else base) for x in range(n))",
            _peak(),
            147,
        ),
        (
            "standby",
            "sum((rate - x if p*x*x + q*x + r > 0 else reserve) for x in range(n))",
            _standby(),
            87,
        ),
    )
