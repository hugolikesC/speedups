"""One deliberate defect per input, with two corrected tariff examples."""


def _band():
    return dict(n=8, a=1, b=-7, c=10, fee=4, base=2)


def _rate(n=6):
    return dict(n=n, p=1, q=-8, r=12, rate=15)


def cases():
    return (
        ("offset",
         "sum(3*x + fee if a*x*x + b*x + c <= 0 else base for x in range(n + 1))",
         _band()),
        ("start",
         "sum(3*x + fee if a*x*x + b*x + c <= 0 else base for x in range(1, n))",
         _band()),
        ("unpack",
         "sum(3*x + fee if a*x*x + b*x + c <= 0 else base for [x] in range(n))",
         _band()),
        ("filtered",
         "sum(3*x + fee if a*x*x + b*x + c <= 0 else base for x in range(n) if a*x*x + b*x + c <= 0)",
         _band()),
        ("bodystop",
         "sum(rate - n if p*x*x + q*x + r == 0 else 2*x + 1 for x in range(n))",
         _rate()),
        ("indexterm",
         "sum(rate - x if p*x*x + q*x + x == 0 else 2*x + 1 for x in range(n))",
         dict(n=6, p=1, q=-8, rate=15)),
        ("flag",
         "sum(rate - x if p*x*x + q*x + r == 0 else 2*x + 1 for x in range(n))",
         _rate(True)),
        ("negative",
         "sum(rate - x if p*x*x + q*x + r == 0 else 2*x + 1 for x in range(n))",
         _rate(-1)),
    )


def positive():
    return (
        ("inband",
         "sum(3*x + fee if a*x*x + b*x + c <= 0 else base for x in range(n))",
         _band(), 66),
        ("endrate",
         "sum(rate - x if p*x*x + q*x + r == 0 else 2*x + 1 for x in range(n))",
         _rate(), 44),
    )
