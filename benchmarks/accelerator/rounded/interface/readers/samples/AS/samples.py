def samples():
    return (
        ("sum(rate*((3*x+11)//12) for x in range(n))", {"n": 25, "rate": 9}),
        ("sum(-((stock-3*x)//8)**(2) + 2*x for x in range(n))",
         {"n": 24, "stock": 5}),
        ("sum(3*((10*x-20)//25) - (2*x-4)//5 for x in range(n))", {"n": 19}),
        ("sum( (x*x - x**2 + 7*x - loss) // (unit + x - x) for x in range(n) )",
         {"n": 32, "loss": 9, "unit": 6}),
        ("sum((1 + x - ((2*x+9)//7))**3 for x in range(n))", {"n": 0}),
        ("sum(1000001*(x//4) - (2*x)//8 for x in range(n))", {"n": 1000000000000000}),
        ("sum((x//3)**0//2 for x in range(n))", {"n": 9}),
        ("sum((3*x-2)//4 - (6*x-3)//8 for x in range(n))", {"n": 40}),
        ("sum((x+3)//04 for x in range(n))", {"n": 12}),
        ("sum(PackSize*((x+3)//4) for x in range(n))", {"n": 8, "PackSize": 6}),
    )
