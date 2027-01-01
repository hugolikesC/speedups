def samples():
    return (
        ("sum((size + x*step + box - 1)//box for x in range(n))",
         {"n": 19, "size": 28, "step": 3, "box": 10}),
        ("sum(-((x-5)//3)**2 + (+x)*((x-5)//3) for x in range(n))", {"n": 14}),
        ("sum((((6*x-9)//15)+1)*((2*x-3)//5) for x in range(n))", {"n": 21}),
        ("sum( ((x*x - x**2 + 4*x - 1) // (x + 7 - x))**3 for x in range(n) )",
         {"n": 9}),
        ("sum((x//2)**(2) for x in range(n))", {"n": 8}),
        ("sum((x//2)**0 + (x+1)//2 for x in range(n))", {"n": 0}),
        ("sum((0*(x//3)+x)//3 for x in range(n))", {"n": 6}),
        ("sum((x//07)*x for x in range(n))", {"n": 11}),
        ("sum((x//7) * * 2 for x in range(n))", {"n": 8}),
        ("sum((x//5)**2 * x**2 for x in range(n))", {"n": 9}),
    )
