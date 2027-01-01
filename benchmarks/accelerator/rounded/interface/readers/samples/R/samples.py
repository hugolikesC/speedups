def samples():
    return (
        ("sum((base+step*x)//crate for x in range(n))",
         {"n": 0, "base": 35, "step": 3, "crate": 8}),
        ("sum(((x-7)//4) * (-x**2+3) for x in range(n))", {"n": 26}),
        ("sum(((6*x-9)//15)**2 + (2*x-3)//5 for x in range(n))", {"n": 31}),
        ("sum((x**2-x*x-x+5)//(3+x-x) for x in range(n))", {"n": 14}),
        ("sum(((x//4)**0)//2 for x in range(n))", {"n": 5}),
        ("sum((x//4)**(2) for x in range(n))", {"n": 15}),
        ("sum((x//3)**2 * (x//3)**2 for x in range(n))", {"n": 33}),
        ("sum((x+2)//3 + (2*x+5)//6 for x in range(n))", {"n": 10}),
        ("sum(1000001*(x//7) for x in range(n))", {"n": 21}),
        ("sum((00+x)//4 for x in range(n))", {"n": 24}),
    )
