def samples():
    return (
        ("sum((step*x + offset)//period for x in range(n))",
         {"n": 17, "step": -7, "offset": 5, "period": 8}),
        ("sum((price + x)*((3*x - 2)//7) for x in range(n))",
         {"n": 71, "price": 13}),
        ("sum(-((6*x-4)//14)**2 + (3*x-2)//7 for x in range(n))",
         {"n": 19}),
        ("sum ( ((x*x - x**2 + 3*x + 1) // (x - x + 5)) ** 3 for x in range ( n ) )",
         {"n": 1000000000000000}),
        ("sum((x//5)**(2) for x in range(n))", {"n": 4}),
        ("sum(((x//2)**0)//7 for x in range(n))", {"n": 0}),
        ("sum(x//7 + (2*x+1)//14 for x in range(n))", {"n": 3}),
        ("sum((x//7) + 00 for x in range(n))", {"n": 11}),
        ("sum((x//7)**2 * (x*x) for x in range(n))", {"n": 8}),
        ("sum(1000001*(x//3) for x in range(n))", {"n": 26}),
    )
