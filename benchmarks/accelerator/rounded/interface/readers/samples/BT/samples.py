def samples():
    return (
        ("sum(fee*((span + step*x)//unit) for x in range(n))",
         {"n": 36, "fee": 85, "span": 8, "step": 3, "unit": 9}),
        ("sum ( -((9 - 3*x)//6)**2 + x*((3-x)//2) for x in range ( n ) )",
         {"n": 16}),
        ("sum((2 + x - (x//pitch))**3 for x in range(n))",
         {"n": 23, "pitch": 7}),
        ("sum((x**2 - x*x - 5*x + 1)//(base + x - x) for x in range(n))",
         {"n": 6, "base": 4}),
        ("sum(1000000*((a*x + b)//d) for x in range(n))",
         {"n": 0, "a": -1000000000000000, "b": 1000000000000000,
          "d": 1000000000000000}),
        ("sum((x//3)**(2) for x in range(n))", {"n": 7}),
        ("sum(((x//2)**0 + x)//3 for x in range(n))", {"n": 20}),
        ("sum((2*x+1)//6 - (4*x+3)//12 for x in range(n))", {"n": 12}),
        ("sum((x//7)*(x//7)*x**2 for x in range(n))", {"n": 5}),
        ("sum((x+1) / / 3 for x in range(n))", {"n": 27}),
    )
