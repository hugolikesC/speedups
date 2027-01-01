def samples():
    return (
        ("sum(weight * ((rise*x - offset)//step) for x in range(n))",
         {"n": 96, "weight": 18, "rise": -3, "offset": 2, "step": 7}),
        ("sum(((6*x-9)//15)**2 - (2*x-3)//5 for x in range(n))", {"n": 28}),
        ("sum(-(x//7)**2 + (-x)**2 + x*(x//7) for x in range(n))", {"n": 64}),
        ("sum((x**2 - x*x - 3*x + 2)//(x-x+5) for x in range(n))", {"n": 0}),
        ("sum ( 1000000 * ((x + 1) // 4)  for x in range ( n ) )", {"n": 10}),
        ("sum((x+1)//7 - x//7 for x in range(n))", {"n": 3}),
        ("sum(x//4 + 2 * * 3 for x in range(n))", {"n": 7}),
        ("sum((8 + 0*(x//2))//3 for x in range(n))", {"n": 17}),
        ("sum((x // 7) ** (2) for x in range(n))", {"n": 24}),
        ("sum(x//5 + (rate**2*(1+x)) * (rate**2*(1-2*x+x**2)) * 0 for x in range(n))",
         {"n": 1, "rate": 1000000000000000}),
    )
