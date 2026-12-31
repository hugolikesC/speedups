"""Small synthetic workshop tariffs with signed prices and adjustments."""


def cases():
    return (
        (
            "negatedrate",
            "sum((x + -rate if a*x*x + b*x + c <= 0 else 4) for x in range(n))",
            dict(n=8, a=1, b=-7, c=10, rate=3),
        ),
        (
            "unaryplus",
            "sum((+x if a*x*x + b*x + c != 0 else 7) for x in range(n))",
            dict(n=9, a=2, b=-8, c=6),
        ),
        (
            "doubleminus",
            "sum((--4 if a*x*x + b*x + c == 0 else 2*x) for x in range(n))",
            dict(n=7, a=1, b=-6, c=9),
        ),
        (
            "subtracted",
            "sum((2*x - -1 if a*x*x - b*x + c > 0 else -4) for x in range(n))",
            dict(n=8, a=-1, b=-6, c=-5),
        ),
        (
            "reversed",
            "sum((8 if 0 <= a*x*x + b*x + c else 2) for x in range(n))",
            dict(n=6, a=-1, b=4, c=0),
        ),
        (
            "halfprice",
            "sum((x//2 if a*x*x + b*x + c < 0 else 9) for x in range(n))",
            dict(n=10, a=1, b=-10, c=16),
        ),
        (
            "lowrebate",
            "sum((1 if a*x*x + b*x + c >= 0 else -1000001) for x in range(n))",
            dict(n=5, a=1, b=1, c=1),
        ),
        (
            "lowcoefficient",
            "sum((2*x if a*x*x + b*x + c < 0 else 5) for x in range(n))",
            dict(n=7, a=-(10**30) - 1, b=-7, c=10),
        ),
    )


def positive():
    return (
        (
            "deductrate",
            "sum((x - rate if a*x*x + b*x + c <= 0 else 4) for x in range(n))",
            dict(n=8, a=1, b=-7, c=10, rate=3),
            18,
        ),
        (
            "signedslope",
            "sum((2*x - -1 if a*x*x + b*x + c > 0 else -4) for x in range(n))",
            dict(n=8, a=-1, b=6, c=-5),
            1,
        ),
    )
