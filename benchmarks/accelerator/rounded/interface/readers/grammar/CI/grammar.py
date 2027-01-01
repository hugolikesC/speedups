"""Check which occurrences of x and n belong to the generator header."""


def examples():
    return (
        # Correct bindings, including parameter names that only resemble them.
        ("sum(x//4 for x in range(n))", {"n": 0}),
        ("sum ( (7 - 2*x) // 5   for  x  in  range ( n ) )", {"n": 10**15}),
        ("sum((x//3)for x in range(n))", {"n": 17}),
        ("sum((x2*x+n2)//4 for x in range(n))", {"n": 7, "x2": -3, "n2": 7}),
        ("sum((X*x+N)//2 for x in range(n))", {"n": 13, "X": 1, "N": -2}),
        ("sum(n_//5 for x in range(n))", {"n": 11, "n_": 8}),

        # Grouping preserves Python's generator and name nodes.
        ("sum(x//4 for (x) in range(n))", {"n": 8}),
        ("sum(x//4 for x in range((n)))", {"n": 8}),
        ("sum(x//4 for x in (range(n)))", {"n": 8}),
        ("sum((x//4 for x in range(n)))", {"n": 8}),

        # Substituting a different name or an equal-valued expression.
        ("sum(y//4 for y in range(n))", {"n": 8}),
        ("sum(x//4 for X in range(n))", {"n": 8}),
        ("sum(x//4 for n in range(x))", {"n": 8}),
        ("sum(x//4 for x in range(n2))", {"n": 8, "n2": 8}),
        ("sum(x//4 for x in range(+n))", {"n": 8}),
        ("sum(x//4 for x in range(n+0))", {"n": 8}),
        ("sum(x//4 for x in range(8))", {"n": 8}),

        # The range length cannot be used in the summand, even if cancelled.
        ("sum((x+n-n)//4 for x in range(n))", {"n": 8}),
        ("sum(x//n for x in range(n))", {"n": 4}),
        ("sum((x//4)**n for x in range(n))", {"n": 2}),
        ("sum(0*n + x//4 for x in range(n))", {"n": 0}),

        # A correct suffix alone cannot establish a complete loop.
        ("sum(x//4 for x in range(n) for x in range(n))", {"n": 8}),
        ("sum(x//4 forx in range(n))", {"n": 8}),
        ("sum(x//4 for x inrange(n))", {"n": 8}),
    )
