def samples():
    return (
        ("sum((rate*x + start)//batch for x in range(n))",
         {"n": 32, "rate": -3, "start": 9, "batch": 7}),
        ("sum ( -((2*x - 4)//6)**2 + ((x - 2)//3)*x for x in range ( n ) )",
         {"n": 17}),
        ("sum(((x**2 - x*x + 3*x - 2)//(x-x+5) - x)**3 for x in range(n))",
         {"n": 12}),
        ("sum(1000000*((cap*x-cap)//cap) for x in range(n))",
         {"n": 1000000000000000, "cap": 1000000000000000}),
        ("sum((m*m*(1+x))*(m*m*(1-2*x+x*x))*0 + x//3 for x in range(n))",
         {"n": 6, "m": 1000000000000000}),
        ("sum((x//7)**(2) for x in range(n))", {"n": 0}),
        ("sum((x//3)**0 + x//4 for x in range(n))", {"n": 8}),
        ("sum((0*(x//2)+x)//2 for x in range(n))", {"n": 15}),
        ("sum((x//5)**2**1 for x in range(n))", {"n": 3}),
        ("sum((x + 00)//5 for x in range(n))", {"n": 11}),
    )
