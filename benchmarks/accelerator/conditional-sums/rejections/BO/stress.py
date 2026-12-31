"""Independent mistakes in two synthetic pricing rules."""


def positive():
    """Return the two corrected rules and their totals."""
    return (
        (
            "bracket",
            "sum((rate*x if a*x*x + b*x + c <= 0 else rate + fee) for x in range(n))",
            dict(n=8, a=1, b=-7, c=10, rate=3, fee=15),
            114,
        ),
        (
            "premium",
            "sum((x*x + 5 if p*x*x + q*x + r == 0 else base) for x in range(n))",
            dict(n=7, p=1, q=-6, r=8, base=3),
            45,
        ),
    )


def cases():
    """Return eight independent invalid inputs, each with one mistake."""
    (_, bracket, first, _), (_, _, second, _) = positive()
    return (
        (
            "elsespelling",
            "sum((rate*x if a*x*x + b*x + c <= 0 esle rate + fee) for x in range(n))",
            first.copy(),
        ),
        (
            "missingrate",
            "sum((rate*x if a*x*x + b*x + c <= 0 else raet + fee) for x in range(n))",
            first.copy(),
        ),
        (
            "extrafactor",
            "sum((rate*x if a*x*x*x + b*x + c <= 0 else rate + fee) for x in range(n))",
            first.copy(),
        ),
        ("textfee", bracket, dict(first, fee="15")),
        (
            "assignment",
            "sum((x*x + 5 if p*x*x + q*x + r = 0 else base) for x in range(n))",
            second.copy(),
        ),
        (
            "power",
            "sum((x**2 + 5 if p*x*x + q*x + r == 0 else base) for x in range(n))",
            second.copy(),
        ),
        (
            "wrongstop",
            "sum((x*x + 5 if p*x*x + q*x + r == 0 else base) for x in range(n+1))",
            second.copy(),
        ),
        (
            "leadingzero",
            "sum((x*x + 05 if p*x*x + q*x + r == 0 else base) for x in range(n))",
            second.copy(),
        ),
    )
