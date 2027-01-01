def samples():
    return (
        ("sum(price*((s*x+offset)//batch) for x in range(n))",
         {"n": 61, "price": 43, "s": 5, "offset": -7, "batch": 12}),
        ("sum ( -(x//4)**2 + (-x)**2 * (x//4) for x in range(n) )", {"n": 24}),
        ("sum((-6*x+12)//18 + x*((-x+2)//3) for x in range(n))", {"n": 19}),
        ("sum((x*x-x**2+4*x+5)//(x-x+3) for x in range(n))", {"n": 22}),
        ("sum((t**2*(x+1))*(t**2*(x-1)**2)*0 + x//2 for x in range(n))",
         {"n": 8, "t": 1000000000000000}),
        ("sum((1+(x//3)**0)//2 for x in range(n))", {"n": 9}),
        ("sum((x//3)**(2) * x**2 for x in range(n))", {"n": 40}),
        ("sum(x // 03 for x in range(n))", {"n": 7}),
        ("sum(x//5 + (2*x+1)//10 for x in range(n))", {"n": 23}),
        ("sum(((x+1)//4)**((3)) - 1000000*x for x in range(n))", {"n": 0}),
    )
