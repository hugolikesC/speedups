def samples():
    return (
        ("sum(price * ((base + step*x + capacity - 1)//capacity) for x in range(n))",
         {"n": 37, "price": 230, "base": 15, "step": 3, "capacity": 8}),
        ("sum(7 + x * ((stock - used*x)//lot)**2 for x in range(n))",
         {"n": 18, "stock": 54, "used": 5, "lot": 7}),
        ("sum(((6*x - 12)//18)**0 + ((x-2)//3)**3 for x in range(n))", {"n": 0}),
        ("sum(-((x-4)//5)**2 + (-((x-4)//5))**2 + x for x in range(n))", {"n": 12}),
        ("sum((x**2 - x*x + 7*x - 2)//(x-x+9) for x in range(n))", {"n": 65}),
        ("sum( (Base + x) // carton for x in range(n) )", {"n": 10, "Base": 17, "carton": 4}),
        ("sum(x / / 3 for x in range(n))", {"n": 10}),
        ("sum(((x//3)**0 + x)//2 for x in range(n))", {"n": 26}),
        ("sum((3*x+1)//9 + (6*x+3)//18 for x in range(n))", {"n": 17}),
        ("sum(1000001*((x+5)//6) for x in range(n))", {"n": 14}),
    )
