"""Check signed rounded lines under changes of units."""


def examples():
    small = "((-3*x-5)//7)"
    twice = "((-6*x-10)//14)"
    triple = "((-9*x-15)//21)"
    limit = 10**15
    scaled = "((a*x+b)//d) + ((2*a*x+2*b)//(2*d))"

    def job(body, n=23, **values):
        return "sum(" + body + " for x in range(n))", dict(n=n, **values)

    return (
        job(f"{small} + {twice}"),
        job(f"{twice} - {small}", n=0),
        job(f"{twice} * {triple}"),
        job(f"{small}**0 + x*{triple}"),
        job(f"({twice} - {twice}) + {small}**3"),
        job("(-x)//11 + (-7*x)//77"),
        job("(-5)//8 - (-15)//24"),
        job("(-x+7)//4 + (14-2*x)//8"),
        job("(5*x-11)//6 + (15*x-33)//18"),
        job(f"{small} + (k*(3*x+5))//(-7*k)", k=-5),
        job(f"-{twice}**2 + {small}**(2)"),
        job(scaled, a=-limit//2, b=1-limit//2, d=limit//2),
        job(f"-1000000*{triple} + 0*{small}"),
        # Extra parentheses around the entire generator are legal.
        (f"sum(({small} + {twice} for x in range(n)))", {"n": 37}),
        # Matching ratios still require strictly positive divisors.
        job(f"{small} + (6*x+10)//(-14)"),
        job(f"{small} + (k*(-3*x-5))//(7*k)", k=0),
        job(f"{small} + (-7*x-10)//14"),
        job(f"{small} + (-6*x-9)//14"),
        job(f"{small} + (-6*x-10)//15"),
        job(f"{small} + 0*((-6*x-11)//14)"),
        # The two signed slope cross products differ by exactly one.
        job("((1-d)*x)//d + ((2-d)*x)//(d-1)", d=limit),
        job(scaled, a=-2, b=-5, d=limit//2+1),
        job(f"{small} + ((-3*x-5)*(1+x))//(7*(1+x))"),
        job(f"-1000000*{twice} - {small}"),
    )
