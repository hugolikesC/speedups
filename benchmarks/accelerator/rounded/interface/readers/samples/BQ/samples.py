def samples():
    return (
        ("sum(fee*((cartons + step*x + slots - 1)//slots) for x in range(n))",
         {"n": 19, "fee": 65, "cartons": 18, "step": 3, "slots": 8}),
        ("sum( (x+1) * ((opening - gain*x)//pack)**2 for x in range(n) )",
         {"n": 23, "opening": 42, "gain": 5, "pack": 7}),
        ("sum(((6*x-10)//14)**0 + (3*x-5)//7 for x in range(n))",
         {"n": 37}),
        ("sum(-(x//3)**2 + (-(x//3))**(2) + x for x in range(n))",
         {"n": 8}),
        ("sum((x**2-x*x+3*x-5)//(x-x+7) for x in range(n))",
         {"n": 12}),
        ("sum(x//4 + scale**3*(1+x)**2*(part*(2*x-1))"
         " - scale**3*part*(2*x**3+3*x**2-1) for x in range(n))",
         {"n": 9, "scale": 1000000000000000, "part": 300000000000000}),
        ("sum(x//((x//2)**0) for x in range(n))",
         {"n": 16}),
        ("sum((2*x+1)//6 + (4*x+3)//12 for x in range(n))",
         {"n": 13}),
        ("sum((x//2)**2**0 for x in range(n))",
         {"n": 5}),
        ("sum(((2*x+1)//7)*00 for x in range(n))",
         {"n": 3}),
    )
