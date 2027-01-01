def samples():
    return (
        ("sum(rate*((load+x)//width) for x in range(n))",
         {"n": 24, "rate": 17, "load": 11, "width": 4}),
        ("sum(((-14*x+10)//6)**3 - x*((-7*x+5)//3)**2 for x in range(n))",
         {"n": 19}),
        ("sum( -x**2 + (-x)**2 + ((x-6)//3) for x in range(n) )",
         {"n": 8}),
        ("sum((x**2-x*x+3*x+1)//(5+x-x) for x in range(n))",
         {"n": 7}),
        ("sum((x//3)**(2) for x in range(n))", {"n": 9}),
        ("sum(((x//3)**0)//2 for x in range(n))", {"n": 6}),
        ("sum((x-3)//2 + (2*x-5)//4 for x in range(n))", {"n": 11}),
        ("sum(1000001*(x//2) for x in range(n))", {"n": 17}),
        ("sum((x+00)//4 for x in range(n))", {"n": 8}),
        ("sum(x / / 2 for x in range(n))", {"n": 12}),
    )
