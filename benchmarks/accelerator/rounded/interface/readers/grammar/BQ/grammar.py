"""Adjacent and separated stars and slashes in rounded charge formulas."""


def examples():
    bodies = (
        "((x+3)//4)*2",
        "((x+3)//4)**2",
        "((x+3)//4) * * 2",
        "((x+3)//4)***2",
        "x*2//3",
        "x//3*2",
        "x//(3*2)",
        "x//3**2",
        "-(x//5)**2",
        "(-(x//5))**2",
        "(x//5)**(2)**1",
        "((x//5)**2)**1",
        "x//2 + (x+1)/2",
        "x//2 + (x+1) / / 2",
        "x//2 + (x+1)///2",
        "x//2 + (x+1)////2",
        "x//2 + 0*(2*x/4)",
        "x//2 + 0*(2*x//4)",
        "x//2 + 0*(2*x//3)",
        "((x//2)**0)//2",
        "x//(-2)**2",
        "x//-2**2",
    )
    return tuple((f"sum({body} for x in range(n))", {"n": 31})
                 for body in bodies) + (
        ("sum(fee * ((stride*x + extra) // size) ** ( 3 ) for x in range(n))",
         {"n": 12, "fee": 17, "stride": 3, "extra": 6, "size": 7}),
        ("sum((fee * ((stride*x + extra) // size) ** 3 for x in range(n)))",
         {"n": 12, "fee": 17, "stride": 3, "extra": 6, "size": 7}),
    )
