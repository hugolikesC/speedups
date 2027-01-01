"""Cancellation in the divisor of a rounded affine quantity."""


def examples():
    def job(body, n=37, **params):
        return "sum(" + body + " for x in range(n))", dict(n=n, **params)

    cap = 10**15
    return (
        # Matching linear, quadratic and cubic terms leave positive constants.
        job("(rate*x + fee)//(batch + x - x)", rate=3, fee=7, batch=4),
        job("(2*x + offset)//(x*step + 3 - step*x)", offset=-6, step=-5),
        job("(base - x*loss)//(x*(factor-2)+1-(factor*x-2*x))",
            base=36, loss=3, factor=-4),
        job("(x+9)//((x+side)*(x-side)-x**2+side**2+pitch)", side=7, pitch=8),
        job("(x-4)//((x+1)**3 - x**3 - 3*x*(x+1))"),
        job("(x**2 - (x-gap)**2)//((x-x)**0 + size)", gap=5, size=2),
        job("(x*q - q*x + 7)//((x+u)**2 - x*(x+2*u))", q=17, u=-3),
        job("(6*x-8)//(12+4*x-x*4) + ((3*x-4)//(6+x-x))**2"),

        # Final weights and divisor touch their respective limits.
        job("(unit**2+1-1) * ((x+1)//(5+x-x))", unit=1000),
        job("(unit**2+1) * ((x+1)//(5+x-x))", unit=1000),
        job("(a*x-a)//(a + x*a - a*x)", n=cap, a=cap),
        job("(a*x-a)//(a + 1 + x*a - a*x)", a=cap),

        # A zero, negative or variable divisor stays invalid even for one row.
        job("x//((x+slots)-x-slots)", slots=3),
        job("x//(x-(x+debt))", debt=1),
        job("x//((step+1)*x-step*x+batch)", step=12, batch=9),
        job("x//((x+1)**2-x*x-1-x)"),
        job("x//(x+capacity)", n=1, capacity=10),

        # Local violations survive later cancellation.
        job("(2*x+1)//(batch + (x//3) - (x//3))", batch=6),
        job("x//(batch+(x//2)**0)", batch=6),
        job("x//(5+x**2*x**2-x**2*x**2)"),

        # Intermediate coefficients at, above and temporarily above the cap.
        job("x//(a**3*a*x - x*a**3*a + 4)", a=cap),
        job("x//((a**3*a+1)*x - x*(a**3*a+1) + 4)", a=cap),
        job("x//((a**2*(3*x+1+x**2))*(a*b*(1-x))"
            " - a**3*b*(1+2*x-2*x**2-x**3) + 2)", a=cap, b=cap//2),
        job("((a+1)*x-x)//((a*x+1)**2-(a*x)**2-2*a*x+3)", n=0, a=cap),
    )
