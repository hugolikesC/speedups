def samples():
    return (
        ("sum(rate*((load+gain*x+cap-1)//cap) for x in range(n))",
         {"n": 22, "rate": 130, "load": 28, "gain": 5, "cap": 12}),
        ("sum ( ((a*x+b)//d)**2 - x**2 for x in range ( n ) )",
         {"n": 17, "a": -9, "b": 8, "d": 4}),
        ("sum(((6*x-8)//10)*(1+((3*x-4)//5)) for x in range(n))", {"n": 41}),
        ("sum((x**2-x*x-7*x+6)//(x-x+4) for x in range(n))", {"n": 3}),
        ("sum(-x**2*(x//5)+(-x)**2 for x in range(n))", {"n": 8}),
        ("sum((x//3)**(2) for x in range(n))", {"n": 5}),
        ("sum(0*(x//3)**2**0 for x in range(n))", {"n": 1}),
        ("sum((0*(x//7)+x)//7 for x in range(n))", {"n": 0}),
        ("sum((00+x)//3 for x in range(n))", {"n": 13}),
        ("sum(1000001*(x//3) for x in range(n))", {"n": 11}),
    )
