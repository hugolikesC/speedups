def samples():
    return (
        (
            "sum(rate*((base + rise*x + unit - 1)//unit) for x in range(n))",
            {"n": 43, "rate": 115, "base": 17, "rise": 3, "unit": 8},
        ),
        (
            "sum( (x+2) * ((balance - loss*x)//pack) for x in range(n) )",
            {"n": 24, "balance": 30, "loss": 4, "pack": 6},
        ),
        ("sum(((6*x-9)//15)**(2) - (2*x-3)//5 for x in range(n))", {"n": 71}),
        ("sum(-(x//4)**2 + (-(x//4))**2 + (x//4)**0 for x in range(n))", {"n": 8}),
        ("sum(((x*x-x**2+x+2)//(x-x+3))*x**2 for x in range(n))", {"n": 12}),
        ("sum(((x//2)*0+x)//3 for x in range(n))", {"n": 15}),
        ("sum(x//3 + (2*x+1)//6 for x in range(n))", {"n": 33}),
        ("sum(x / / 3 for x in range(n))", {"n": 19}),
        ("sum((x//3)**2**0 for x in range(n))", {"n": 22}),
        (
            "sum((k**2*(1+x))*(k**2*(1-2*x+x**2))*0 + x//3 for x in range(n))",
            {"n": 9, "k": 1000000000000000},
        ),
    )
