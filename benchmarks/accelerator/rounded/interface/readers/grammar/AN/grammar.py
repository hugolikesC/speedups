"""Check the signed intermediate coefficient limit before final cancellation."""


def examples():
    y = "((5*x-3)//7)"
    limit = "((u**2)**3)"
    rows = [
        ("sum((5*x-3)//7 for x in range(n))", {"n": 9}),
        ("sum(rate*((load-2*x)//seats)-x**2 for x in range(n))",
         {"n": 13, "rate": 19, "load": 14, "seats": 6}),
    ]

    def add(body, **extra):
        rows.append((f"sum({body} for x in range(n))", {"n": 9, "u": 10**10, **extra}))

    # Reach the limit exactly or overshoot it before subtracting.
    for sign in ("+", "-"):
        add(f"{y}{sign}({limit}-({limit}-1))")
        add(f"{y}+({sign}{limit}{sign}1)-({sign}{limit})")
        add(f"({sign}{limit})*{y}-({sign}({limit}-1))*{y}")

    # The numerator and divisor must respect the same intermediate bound.
    for delta in (0, 1):
        diff = f"({limit}+{delta}-{limit})"
        add(f"(x-1+{diff})//3")
        add(f"(x-1)//(3+{diff})")

    # A times D is exactly 10**60 + 1. Each pair reverses the order
    # in which a signed unit and the larger product enter one coefficient.
    a = "(u**2+1)"
    d = "((u**2)**2-u**2+1)"
    for variable, factor in (("x", ""), (y, "*x")):
        for sign, other in (("+", "-"), ("-", "+")):
            right = f"({variable}{factor}{sign}{d}{factor})"
            for left in (f"({a}*{variable}{other}1)", f"({other}1+{a}*{variable})"):
                add(f"{y}+0*({left}*{right})")

    # The square's cross term has magnitude exactly the limit at delta zero.
    for sign in ("+", "-"):
        for delta in (0, 1):
            add(f"{y}+0*(u**3*x{sign}(half*u**2+{delta}))**2", half=5*10**9)
    return tuple(rows)
