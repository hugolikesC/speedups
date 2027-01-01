"""Sign placement around small powers in rounded planning totals."""


def examples():
    pairs = (
        # A sign outside an even or zeroth power reverses the result.
        ("-(x//3)**2", {}),
        ("(-(x//3))**2", {}),
        ("-(x//3)**0", {}),
        ("(-(x//3))**0", {}),
        ("-((x-4)//3)**3", {}),
        ("(-((x-4)//3))**3", {}),
        # Check the sign before deciding if a numerator is affine.
        ("(-x**2 + x*x + x)//3", {}),
        ("((-x)**2 + x*x + x)//3", {}),
        # An ungrouped minus makes the divisor negative.
        ("x//-2**2", {}),
        ("x//(-2)**2", {}),
        ("x//-(-2)**2", {}),
        ("x//(-(-2))**2", {}),
        # Shifted bases, products, proportional lines and the price limit.
        ("- (x - (x//4)) ** ((2)) * (x+1)", {}),
        ("-+-((x-7)//5)**2 + x", {}),
        ("x - -(x//5)**2", {}),
        ("-((2*x-4)//6)**2 + (-((x-2)//3))**2", {}),
        ("-rate**2 * (x//3)", {"rate": -1000}),
        ("-(rate**2) * (x//3)", {"rate": -1001}),
        # A literal exponent may be grouped. A sign makes it an expression.
        ("-(x//4)**(-0)", {}),
        ("-(x//4)**+2", {}),
        ("-(x//4)**-1", {}),
        ("-(x//4)**2**1", {}),
        ("(-((x//4)**2))**1", {}),
        ("(-(x//4)**2)**2", {}),
    )
    return tuple((f"sum({body} for x in range(n))", {"n": 17, **params})
                 for body, params in pairs)
