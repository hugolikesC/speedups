"""Negative syntax and bound fixtures for small packing charges."""


def cases():
    return (
        (
            "repeat",
            "sum((base+x if a*x*x+b*x+c <= 0 else fee) for x in range(n) for tray in range(x))",
            {"n": 7, "a": 1, "b": -5, "c": 6, "base": 4, "fee": 2},
        ),
        (
            "filter",
            "sum((fee+x if a*x*x+b*x+c < 0 else base) for x in range(n) if a*x*x+b*x+c != 0)",
            {"n": 8, "a": 1, "b": -6, "c": 5, "fee": 6, "base": 3},
        ),
        (
            "start",
            "sum((9 if a*x*x+b*x+c > 0 else 3) for x in range(1,n))",
            {"n": 5, "a": 1, "b": -3, "c": 2},
        ),
        (
            "offset",
            "sum((x*rate if a*x*x+b*x+c >= 0 else -2) for x in range(n+1))",
            {"n": 5, "a": -1, "b": 4, "c": 0, "rate": 3},
        ),
        (
            "inner",
            "sum((sum(unit for tray in range(x)) if a*x*x+b*x+c < 0 else rate) for x in range(n))",
            {"n": 6, "a": 1, "b": -4, "c": 3, "unit": 4, "rate": 8},
        ),
        (
            "leak",
            "sum((fee if a*x*x+b*x+c < 0 else (n-x if a*x*x+b*x+c == 0 else 0)) for x in range(n))",
            {"n": 9, "a": 1, "b": -7, "c": 10, "fee": 6},
        ),
        (
            "flag",
            "sum((rate*x if a*x*x+b*x+c != 0 else 5) for x in range(n))",
            {"n": True, "a": 2, "b": -9, "c": 4, "rate": 5},
        ),
        (
            "negative",
            "sum((7 if a*x*x+b*x+c >= 0 else 1+x) for x in range(n))",
            {"n": -1, "a": -2, "b": 7, "c": -3},
        ),
    )


def positive():
    return (
        (
            "multiply",
            "sum(x*(base+x if a*x*x+b*x+c <= 0 else fee) for x in range(n))",
            {"n": 7, "a": 1, "b": -5, "c": 6, "base": 4, "fee": 2},
            65,
        ),
        (
            "zeroout",
            "sum(((fee+x if a*x*x+b*x+c < 0 else base) if a*x*x+b*x+c != 0 else 0) for x in range(n))",
            {"n": 8, "a": 1, "b": -6, "c": 5, "fee": 6, "base": 3},
            36,
        ),
    )
