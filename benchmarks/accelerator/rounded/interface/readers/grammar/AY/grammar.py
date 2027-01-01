"""Cubic degree limits when a factor, coefficient or whole term vanishes."""


def examples():
    forms = (
        # All four monomials of total degree three and a mixed cube.
        ("x**3 + (x//5)", {}),
        ("x**2 * ((x+carry)//pitch)", {"carry": -2, "pitch": 9}),
        ("-x * ((3*x-1)//7)**2", {}),
        ("((2*x+1)//5)**3", {}),
        ("(2 + x - (x//4))**3", {}),

        # Degree four is already too high before a subsequent zero.
        ("((x//4)**2)**2", {}),
        ("x**3 * (x//4)", {}),
        ("x**3*x*0 + x//4", {}),
        ("0*x**3*x + x//4", {}),
        ("(x-x)*(x//4)**3*x", {}),
        ("(x*(x//2)**3)**0", {}),
        ("((x//2)**3)**0 * x**3", {}),

        # Cancellation and parameter substitution can lower the degree.
        ("((x//2)-(x//2))**0", {}),
        ("(((x//2)-(x//2))**3)**3", {}),
        ("(gain*x**2 + x)**3 + x//4", {"gain": 0}),
        ("(x + gain*x*x)**3 + x//4", {"gain": 1}),
        ("(((2*x)//6)**2 - (x//3)**2 + x)**3", {}),
        ("(x*x-x**2+x)//(1+(x-x)**3)", {}),

        # Taking a zeroth power or multiplying by zero retains line identity.
        ("((x//3)**0 + x)//2", {}),
        ("0*(x//3) + x//4", {}),
        ("0*((2*x)//6) + x//3", {}),
        ("(x//3)**(1+1)", {}),
        ("((x//3)**(2))**1", {}),

        # The unscaled product is -1 + x + x**2 - x**3. A partial
        # coefficient reaches twice the permitted final intermediate bound.
        ("(m*m*(1+x)*(m*m*(2*x-1-x*x)))*0 + x//3", {"m": 10**15}),
    )
    return tuple(("sum(" + body + " for x in range(n))", {"n": 41, **values})
                 for body, values in forms)
