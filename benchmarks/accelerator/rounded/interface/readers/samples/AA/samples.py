def samples():
    return (
        ("sum((base - step*x)//batch for x in range(n))",
         {"n": 13, "base": 7, "step": 3, "batch": 4}),
        ("sum(-(x//5)**2 + (-x)**2 for x in range(n))", {"n": 9}),
        ("sum((6*x-9)//12 - (2*x-3)//4 for x in range(n))", {"n": 30}),
        ("sum((x*x - x**2 + x)//(d + x - x) for x in range(n))",
         {"n": 12, "d": 6}),
        ("sum(((x//4)**0)//2 for x in range(n))", {"n": 15}),
        ("sum(((x+1)//4)**3 * x for x in range(n))", {"n": 8}),
        ("sum(x//2**2**1 for x in range(n))", {"n": 26}),
        ("sum(x//02 for x in range(n))", {"n": 21}),
        ("sum(1000000*((1 - limit*x)//limit)**3 for x in range(n))",
         {"n": 1000000000000000, "limit": 1000000000000000}),
        ("sum ( (x // 7) ** (2) for x in range (n) )", {"n": 16}),
    )
