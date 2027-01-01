"""Grouping around a rounded sum, its generator and its iteration range."""


def examples():
    loop = " for x in range(n)"
    body = "x//3"
    generator = body + loop
    total = "sum(" + generator + ")"
    sources = (
        total,
        "sum((x//3) for x in range(n))",
        "sum ( ((x//3))for x in range ( n ) )",
        "sum(-((x+1)//3) for x in range(n))",
        "sum((-(x+1))//3 for x in range(n))",
        "(" + total + ")",
        "(sum)(" + generator + ")",
        "sum((" + generator + "))",
        "sum(((x//3) for x in range(n)))",
        "sum(x//3 for (x) in range(n))",
        "sum(x//3 for x in (range(n)))",
        "sum(x//3 for x in (range)(n))",
        "sum(x//3 for x in range((n)))",
        "((sum)((x//3 for (x) in ((range)((n))))))",
        "sum(x//3 for x in range((n+0)))",
        "sum(x//3 for x in range((+n)))",
        "sum((x//3 for x) in range(n))",
        "sum((x//3) for x in range(n)))",
        "sum((x//3 for x in range(n))",
        "sum((x//3 for x in range(n))+0)",
    )
    # The body has 191 tokens at 94 pairs. The separate pair limit is 160.
    grouped = tuple("sum(" + "(" * k + body + ")" * k + loop + ")"
                    for k in (94, 95, 160, 161))
    return tuple((source, {"n": 11}) for source in sources + grouped)
