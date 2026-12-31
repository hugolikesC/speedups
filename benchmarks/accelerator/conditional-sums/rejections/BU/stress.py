"""Two small tariffs with isolated defects in literals and operators."""


def _window():
    return {"n": 8, "a": 1, "b": -7, "c": 10, "base": 9}


def _credit():
    return {"n": 7, "p": 1, "q": -6, "r": 8, "fee": 3}


def cases():
    return (
        ("hex", "sum((0x10 + x if a*x*x + b*x + c <= 0 else base) for x in range(n))",
         _window()),
        ("exponent", "sum((1.6e1 + x if a*x*x + b*x + c <= 0 else base) for x in range(n))",
         _window()),
        ("boolean", "sum((15 + True + x if a*x*x + b*x + c <= 0 else base) for x in range(n))",
         _window()),
        ("plus", "sum((+16 + x if a*x*x + b*x + c <= 0 else base) for x in range(n))",
         _window()),
        ("power", "sum((x**2 + 2*x - fee if p*x*x + q*x + r != 0 else -2) for x in range(n))",
         _credit()),
        ("shift", "sum((x*x + (x << 1) - fee if p*x*x + q*x + r != 0 else -2) for x in range(n))",
         _credit()),
        ("negation", "sum((x*x + 2*x + -fee if p*x*x + q*x + r != 0 else -2) for x in range(n))",
         _credit()),
        ("quotient", "sum((x*x + (4 // 2)*x - fee if p*x*x + q*x + r != 0 else -2) for x in range(n))",
         _credit()),
    )


def positive():
    return (
        ("window", "sum((16 + x if a*x*x + b*x + c <= 0 else base) for x in range(n))",
         _window(), 114),
        ("credit", "sum((x*x + 2*x - fee if p*x*x + q*x + r != 0 else -2) for x in range(n))",
         _credit(), 82),
    )
