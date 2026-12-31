"""Nested scheduling charges with a single invalid feature in each case."""

BAND = (
    "sum((rebate if d*x*x+e*x+f == 0 else 2*x+fee) if a*x*x+b*x+c <= 0 "
    "else (late if g*x*x+h*x+k > 0 else base) for x in range(n))"
)
CASCADE = (
    "sum((x+1)*(rush if p*x*x+q*x+r < 0 else -2 if s*x*x+t*x+u == 0 "
    "else basic) for x in range(n))"
)


def _band():
    return dict(n=10, a=1, b=-8, c=12, d=1, e=-8, f=16, g=1, h=-6, k=-7,
                rebate=-5, fee=3, late=11, base=4)


def _cascade():
    return dict(n=8, p=1, q=-5, r=4, s=1, t=-7, u=10, rush=5, basic=2)


def cases():
    missing = _band()
    missing["n"] = 7
    del missing["late"]
    alias = _cascade()
    del alias["u"]
    return (
        ("target",
         "sum((rebate if d*x*x+e*x+f == 1 else 2*x+fee) if a*x*x+b*x+c <= 0 "
         "else (late if g*x*x+h*x+k > 0 else base) for x in range(n))",
         _band()),
        ("cubic",
         "sum((rebate if d*x*x+e*x+f == 0 else 2*x+fee) if a*x*x+b*x+c <= 0 "
         "else (late if g*x*x*x+h*x+k > 0 else base) for x in range(n))",
         _band()),
        ("missing", BAND, missing),
        ("fraction", BAND, dict(_band(), rebate=-5.5)),
        ("alias",
         "sum((x+1)*(rush if p*x*x+q*x+r < 0 else -2 if s*x*x+t*x+t == 0 "
         "else basic) for x in range(n))",
         alias),
        ("power",
         "sum((x+1)*(rush if p*x*x+q*x+r < 0 else -2 if s*x*x+t*x+u == 0 "
         "else basic+x**2) for x in range(n))",
         _cascade()),
        ("limit", CASCADE, dict(_cascade(), u=-(10**30 + 1))),
        ("degree",
         "sum((x+1)*(rush if p*x*x+q*x+r < 0 else -2 if s*x*x+t*x+u == 0 "
         "else basic*x*x*x*x*x*x*x*x) for x in range(n))",
         _cascade()),
    )


def positive():
    return (
        ("band", BAND, _band(), 73),
        ("cascade", CASCADE, _cascade(), 69),
    )
