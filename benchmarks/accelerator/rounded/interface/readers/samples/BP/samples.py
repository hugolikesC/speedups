def samples():
    return (
        ("sum((start + x*step)//size for x in range(n))",
         {"n": 37, "start": 11, "step": 4, "size": 6}),
        ("sum (fee + rate * ((stock - 3*x)//batch) for x in range (n))",
         {"n": 12, "fee": 8, "rate": 41, "stock": 32, "batch": 7}),
        ("sum(((2*x-6)//8) * ((x-3)//4) for x in range(n))", {"n": 22}),
        ("sum(-(x//3)**((2)) + (-x)**2*(x//3) for x in range(n))", {"n": 18}),
        ("sum(-1000000 * (x//d)**3 for x in range(n))",
         {"n": 1000000000000000, "d": 1000000000000000}),
        ("sum(((x//2)-(x//2))//2 for x in range(n))", {"n": 5}),
        ("sum(x//8 + (2*x+1)//16 for x in range(n))", {"n": 16}),
        ("sum(x//03 for x in range(n))", {"n": 2}),
        ("sum((x//2)**2 * x**2 for x in range(n))", {"n": 9}),
        ("sum(x//2 + 0*((a**2*(3*x+1+x**2))*(a*b*(1-x))) for x in range(n))",
         {"n": 8, "a": 1000000000000000, "b": 500000000000000}),
    )
