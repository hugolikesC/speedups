"""Single-unit violations of signed leaf, coefficient and stop limits."""


def cases():
    return (
        ("lowleaf", "sum(-1000001 if a*x*x + b*x + c < 0 else 1000000 for x in range(n))",
         {"n": 7, "a": 1, "b": -6, "c": 5}),
        ("highleaf", "sum(x if a*x*x + b*x + c != 0 else 1000001 for x in range(n))",
         {"n": 5, "a": 1, "b": 0, "c": 1}),
        ("lowrate", "sum((rate + 1) * (x if a*x*x + b*x + c >= 0 else 1) for x in range(n))",
         {"n": 8, "a": -1, "b": 6, "c": 0, "rate": -1000001}),
        ("highrate", "sum(rate - 1 if a*x*x + b*x + c <= 0 else x for x in range(n))",
         {"n": 0, "a": 1, "b": -4, "c": 3, "rate": 1000001}),
        ("lowoffset", "sum(rate * (x + 1) if a*x*x + b*x + c == 0 else -4 for x in range(n))",
         {"n": 6, "a": 10**30, "b": 0, "c": -(10**30) - 1, "rate": 1000000}),
        ("highcurve", "sum(3*x if a*x*x + b*x + c > 0 else 1 for x in range(n))",
         {"n": 4, "a": 10**30 + 1, "b": -(10**30), "c": 0}),
        ("lowstop", "sum(credit if a*x*x + b*x + c <= 0 else 0 for x in range(n))",
         {"n": -1, "a": 1, "b": -2, "c": 1, "credit": -1000000}),
        ("highstop", "sum(2 if a*x*x + b*x + c >= 0 else -3 for x in range(n))",
         {"n": 10**15 + 1, "a": 1, "b": -(10**15), "c": 1}),
    )


def positive():
    return (
        ("leaffloor", "sum(-1000000 if a*x*x + b*x + c < 0 else 1000000 for x in range(n))",
         {"n": 7, "a": 1, "b": -6, "c": 5}, 1000000),
        ("offsetfloor", "sum(rate * (x + 1) if a*x*x + b*x + c == 0 else -4 for x in range(n))",
         {"n": 6, "a": 10**30, "b": 0, "c": -(10**30), "rate": 1000000}, 1999980),
    )
