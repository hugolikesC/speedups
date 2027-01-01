def samples():
    return (
        ("sum((fee + rate*x)*((packs*x+offset)//width) for x in range(n))",
         {"n": 15, "fee": 27, "rate": 2, "packs": 11, "offset": -8, "width": 7}),
        ("sum(-((3*x-7)//5)**2 + (x-((3*x-7)//5))**2 for x in range(n))",
         {"n": 24}),
        ("sum ( ((6*x - 12)//18) * ((x - 2)//3) + x for x in range ( n ) )",
         {"n": 31}),
        ("sum((1 + (x//7)**((0)) - x//7)**3 for x in range(n))",
         {"n": 26}),
        ("sum(1000000*((-1000000000000000*x+1)//1000000000000000) for x in range(n))",
         {"n": 0}),
        ("sum((x+0*(x//2))//2 for x in range(n))", {"n": 11}),
        ("sum((6*x-12)//18 + (x-1)//3 for x in range(n))", {"n": 31}),
        ("sum((x//2)**2*x**2 - (x//2)**2*x**2 for x in range(n))", {"n": 22}),
        ("sum((p**2*(1+2*x+x**2))*(p**2*(1-x))*0+x//3 for x in range(n))",
         {"n": 13, "p": 1000000000000000}),
        ("sum((x+00)//4 for x in range(n))", {"n": 8}),
    )
