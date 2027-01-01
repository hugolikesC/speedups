def samples():
    return (
        ("sum((length+rise*x+bar-1)//bar for x in range(n))",
         {"n": 18, "length": 235, "rise": 7, "bar": 120}),
        ("sum ( -((6*x-10)//14)**2 + x*((3*x-5)//7) for x in range (n) )",
         {"n": 31}),
        ("sum(((x+1)**2-x*x)//(x-x+2) for x in range(n))", {"n": 8}),
        ("sum(((2*x-1)//3)**(2) for x in range(n))", {"n": 14}),
        ("sum(((3*x+2)*p**2*((5-3*x)*p*q))*0 + x//2 for x in range(n))",
         {"n": 12, "p": 1000000000000000, "q": 100000000000000}),
        ("sum(((x//2)**0+1)//2 for x in range(n))", {"n": 9}),
        ("sum(x//5 + (2*x+1)//10 for x in range(n))", {"n": 20}),
        ("sum((00*x+7)//3 for x in range(n))", {"n": 2}),
        ("sum(x / / 9 for x in range(n))", {"n": 11}),
        ("sum((x//3)**3*x - (x//3)**3*x for x in range(n))", {"n": 0}),
    )
