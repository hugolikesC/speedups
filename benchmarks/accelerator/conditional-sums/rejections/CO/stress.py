"""Scalar booth and delivery tariffs with one invalid feature per case."""


def _booth(reserve=3):
    return dict(n=9, base=7, a=1, b=-8, c=0, reserve=reserve)


def _delivery(extra=7):
    return dict(n=8, p=1, q=-7, r=13, extra=extra, fee=2, a=1, b=-7, c=0, rate=5)


def cases():
    return (
        (
            "price_attribute",
            "sum((base.real + 2*x if a*x*x + b*x + c <= 0 else reserve) for x in range(n))",
            _booth(),
        ),
        (
            "reserve_index",
            "sum((base + 2*x if a*x*x + b*x + c <= 0 else reserve[0]) for x in range(n))",
            _booth(),
        ),
        (
            "reserve_list",
            "sum((base + 2*x if a*x*x + b*x + c <= 0 else [reserve]) for x in range(n))",
            _booth(),
        ),
        (
            "reserve_argument",
            "sum((base + 2*x if a*x*x + b*x + c <= 0 else reserve) for x in range(n))",
            _booth((3,)),
        ),
        (
            "extra_tuple",
            "sum(((extra,) if p*x*x + q*x + r < 0 else "
            "(fee if a*x*x + b*x + c == 0 else rate)*(x+1)) for x in range(n))",
            _delivery(),
        ),
        (
            "extra_set",
            "sum(({extra} if p*x*x + q*x + r < 0 else "
            "(fee if a*x*x + b*x + c == 0 else rate)*(x+1)) for x in range(n))",
            _delivery(),
        ),
        (
            "extra_dict",
            "sum(({0: extra} if p*x*x + q*x + r < 0 else "
            "(fee if a*x*x + b*x + c == 0 else rate)*(x+1)) for x in range(n))",
            _delivery(),
        ),
        (
            "extra_argument",
            "sum((extra if p*x*x + q*x + r < 0 else "
            "(fee if a*x*x + b*x + c == 0 else rate)*(x+1)) for x in range(n))",
            _delivery([7]),
        ),
    )


def positive():
    return (
        (
            "booth",
            "sum((base + 2*x if a*x*x + b*x + c <= 0 else reserve) for x in range(n))",
            _booth(),
            135,
        ),
        (
            "delivery",
            "sum((extra if p*x*x + q*x + r < 0 else "
            "(fee if a*x*x + b*x + c == 0 else rate)*(x+1)) for x in range(n))",
            _delivery(),
            153,
        ),
    )
