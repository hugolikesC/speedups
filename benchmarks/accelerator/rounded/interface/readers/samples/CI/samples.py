def samples():
    return (
        ("sum((rate*x+offset)//size for x in range(n))",
         {"n": 57, "rate": -11, "offset": 18, "size": 7}),
        ("sum( ((6*x-9)//12) * ((2*x-3)//4) for x in range(n) )",
         {"n": 15}),
        ("sum(-((x+2)//7)**2 + (-x)**2*((x+2)//7) for x in range(n))",
         {"n": 90}),
        ("sum(scale**3*scale-scale*scale*scale*scale+x//9 for x in range(n))",
         {"n": 0, "scale": 1000000000000000}),
        ("sum((x//3)**(2) for x in range(n))", {"n": 19}),
        ("sum((4*x+2)//8 - (2*x+2)//4 for x in range(n))", {"n": 31}),
        ("sum(((x//5)**0 + x)//5 for x in range(n))", {"n": 29}),
        ("sum(1000001*(x//6) for x in range(n))", {"n": 32}),
        ("sum((3*x-2) / / 5 for x in range(n))", {"n": 16}),
        ("sum((x+00)//5 for x in range(n))", {"n": 24}),
    )
