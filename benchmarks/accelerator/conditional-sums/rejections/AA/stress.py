"""Single-fault examples for two synthetic time-slot tariffs."""


def _flat():
    return {"n": 8, "a": 1, "b": -6, "c": 5}


def _rising():
    return {"n": 7, "u": 1, "v": -7, "w": 10}


def cases():
    return (
        ("assignment",
         "sum(24 if a*x*x + b*x + c = 0 else 9 for x in range(n))",
         _flat()),
        ("chained",
         "sum(24 if a*x*x + b*x + c == 0 == 0 else 9 for x in range(n))",
         _flat()),
        ("leftzero",
         "sum(24 if 0 == a*x*x + b*x + c else 9 for x in range(n))",
         _flat()),
        ("cutoff",
         "sum(24 if a*x*x + b*x + c == 1 else 9 for x in range(n))",
         _flat()),
        ("hexadecimal",
         "sum(10 + 2*x + (0xF if u*x*x + v*x + w < 0 else -3) for x in range(n))",
         _rising()),
        ("decimalpoint",
         "sum(10 + 2*x + (15.0 if u*x*x + v*x + w < 0 else -3) for x in range(n))",
         _rising()),
        ("unaryplus",
         "sum(10 + 2*x + (+15 if u*x*x + v*x + w < 0 else -3) for x in range(n))",
         _rising()),
        ("magnitude",
         "sum(10 + 2*x + (15 if u*x*x + v*x + w < 0 else -1000001) for x in range(n))",
         _rising()),
    )


def positive():
    return (
        ("flat",
         "sum(24 if a*x*x + b*x + c == 0 else 9 for x in range(n))",
         _flat(), 102),
        ("rising",
         "sum(10 + 2*x + (15 if u*x*x + v*x + w < 0 else -3) for x in range(n))",
         _rising(), 127),
    )
