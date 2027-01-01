"""Decimal spellings, spaces and arithmetic at token boundaries."""


def examples():
    bodies = (
        "(x + 0) // 12",
        "(x + 00) // 12",
        "(x + 0 0) // 12",
        "(x + 09) // 12",
        "(x - - 9) // + 12",
        "(x - - 09) // + 12",
        "x // - - 12",
        "x // 012",
        "x // 1 2",
        "x // 1_2",
        "x / / 12",
        "(x//12) * -2**2",
        "(x//12) * (-2)**2",
        "(x//12) * * 2",
        "(x//12) ** ( ( 3 ) )",
        "(x//12) ** ( 03 )",
        "(x//12) ** 0",
        "(x//12) ** 00",
        "(x + 1000000000000000)//1000000000000000",
        "(x + 1000000000000001)//1000000000000000",
        "0 * 10000000000000000 + x // 12",
        "(x//12) * - 1000000",
        "(x//12) * - 1000001",
    )
    ordinary = tuple(("sum(" + body + " for x in range(n))", {"n": 37})
                     for body in bodies)
    # A valid extra pair of parentheses enclosing the entire generator.
    return ordinary + (("sum( ( (x + 2) // 3 for x in range(n) ) )", {"n": 37}),)
