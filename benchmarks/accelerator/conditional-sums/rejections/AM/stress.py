"""Price-list inputs distinguishing reserved names from ordinary ones."""


def cases():
    return (
        (
            "length",
            "sum((len*x + 4 if a*x*x + b*x + c <= 0 else 1) for x in range(n))",
            {"n": 7, "a": 1, "b": -6, "c": 8, "len": 3},
        ),
        (
            "slope",
            "sum((9 - x if min*x*x + slope*x + bias > 0 else -1) for x in range(n))",
            {"n": 6, "min": 1, "slope": -5, "bias": 6},
        ),
        (
            "hidden",
            "sum((x + 3 if a*x*x + b*x + c >= 0 else int) for x in range(n))",
            {"n": 4, "a": 1, "b": 0, "c": 1, "int": 12},
        ),
        (
            "category",
            "sum((class + x*x if a*x*x + b*x + c < 0 else 2) for x in range(n))",
            {"n": 8, "a": 1, "b": -6, "c": 5, "class": 9},
        ),
        (
            "loopword",
            "sum((3*x if base*x*x + while*x + bias == 0 else 4) for x in range(n))",
            {"n": 10, "base": 1, "while": -7, "bias": 12},
        ),
        (
            "bound",
            "sum((n + x if aa*x*x + bb*x + cc != 0 else 0) for x in range(n))",
            {"n": 4, "aa": 1, "bb": -4, "cc": 3},
        ),
        (
            "alias",
            "sum((7 if band*x*x + offset*x + band < 0 else x) for x in range(n))",
            {"n": 5, "band": 2, "offset": -7},
        ),
        (
            "boolean",
            "sum((len_rate*x + 4 if a*x*x + b*x + c <= 0 else 1) for x in range(n))",
            {"n": 7, "a": 1, "b": -6, "c": 8, "len_rate": True},
        ),
    )


def positive():
    return (
        (
            "lengthfixed",
            "sum((len_rate*x + 4 if a*x*x + b*x + c <= 0 else 1) for x in range(n))",
            {"n": 7, "a": 1, "b": -6, "c": 8, "len_rate": 3},
            43,
        ),
        (
            "categoryfixed",
            "sum((class_fee + x*x if a*x*x + b*x + c < 0 else 2) for x in range(n))",
            {"n": 8, "a": 1, "b": -6, "c": 5, "class_fee": 9},
            66,
        ),
    )
