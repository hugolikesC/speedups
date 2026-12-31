"""Single defects in two small scheduling cost expressions."""


_PRICE = "sum((x*2+fee if curve*x*x+tilt*x+gap <= 0 else flat) for x in range(n))"
_PENALTY = "sum(((x-2)*(x-2) if curve*x*x+tilt*x+gap != 0 else bonus) for x in range(n))"


def _prices():
    return {"n": 8, "curve": 1, "tilt": -7, "gap": 10, "fee": 3, "flat": 6}


def _penalties():
    return {"n": 8, "curve": 1, "tilt": -7, "gap": 6, "bonus": 3}


def cases():
    """Return one independent grammar or parameter error per record."""
    return (
        ("division",
         "sum((x//2+fee if curve*x*x+tilt*x+gap <= 0 else flat) for x in range(n))",
         _prices()),
        ("exponent",
         "sum(((x-2)**2 if curve*x*x+tilt*x+gap != 0 else bonus) for x in range(n))",
         _penalties()),
        ("remainder",
         "sum((x*2+fee if curve*x*x+tilt*x+gap <= 0 else flat%2) for x in range(n))",
         _prices()),
        ("negation",
         "sum((x*2+fee if curve*x*x+tilt*x+gap <= 0 else -flat) for x in range(n))",
         _prices()),
        ("flag", _PRICE, dict(_prices(), n=True)),
        ("decimal", _PRICE, dict(_prices(), tilt=-7.0)),
        ("text", _PRICE, dict(_prices(), fee="3")),
        ("sequence", _PENALTY, dict(_penalties(), n=1, bonus=[3])),
    )


def positive():
    """Return the corrected tariff and squared scheduling penalty."""
    return (
        ("tariff", _PRICE, _prices(), 64),
        ("penalty", _PENALTY, _penalties(), 49),
    )
