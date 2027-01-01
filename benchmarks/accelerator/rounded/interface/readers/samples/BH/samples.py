def samples():
    return (
        ("sum(rate*((units+3*x+5)//6) for x in range(n))",
         {"n": 19, "rate": 47, "units": 8}),
        ("sum(-((5-2*x)//7)**2 + x*((15-6*x)//21) for x in range(n))",
         {"n": 20}),
        ("sum(((6*x-12)//18)**0 + ((x-2)//3)**3 for x in range(n))",
         {"n": 13}),
        ("sum((x*x-x**2+amount-x)//(slots+x-x) for x in range(n))",
         {"n": 12, "amount": 80, "slots": 9}),
        ("sum(0*(((1+(x//2)+x)*k**2)*((x*(x//2)+x-(x//2))*k**2)) for x in range(n))",
         {"n": 9, "k": 1000000000000000}),
        ("sum((x//3)**0//2 for x in range(n))", {"n": 5}),
        ("sum(1000001*(x//4) for x in range(n))", {"n": 8}),
        ("sum((x + 01)//3 for x in range(n))", {"n": 14}),
        ("sum((x//7) + ((2*x+1)//14) for x in range(n))", {"n": 0}),
        ("sum((-x//4)**2 * x**2 for x in range(n))", {"n": 6}),
    )
