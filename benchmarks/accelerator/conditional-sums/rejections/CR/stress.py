"""Isolated name and operand defects buried in two price formulas."""


def _packing(name, fields):
    source = (
        "sum(1 + (x + 1) * (base + (low if a*x*x + b*x + c <= 0 else "
        "2 * (pad + (peak if d*x*x + e*x + f == 0 else 3 * (x + "
        + name + "))))) for x in range(n))"
    )
    params = dict(n=7, base=2, low=3, pad=1, peak=7, a=1, b=-4, c=3, d=1, e=-10, f=25)
    params.update(fields)
    return source, params


def _rebate(operand):
    source = (
        "sum(base - (bonus if p*x*x + q*x + r < 0 else (x + 1) * "
        "(unit + x * (2 + (1 if u*x*x + v*x + w != 0 else "
        + operand + ")))) for x in range(n))"
    )
    params = dict(n=6, base=180, bonus=25, unit=2, p=1, q=-6, r=8, u=1, v=-6, w=9)
    return source, params


def cases():
    return (
        ("underscore", *_packing("_rate", {"_rate": 2})),
        ("builtin", *_packing("abs", {"abs": 2})),
        ("missing", *_packing("rate_2", {})),
        ("boolean", *_packing("rate_2", {"rate_2": True})),
        ("negated", *_rebate("-unit")),
        ("power", *_rebate("unit ** 2")),
        ("division", *_rebate("(unit * 4) // 2")),
        ("oversize", *_rebate("1000001")),
    )


def positive():
    return (
        ("packing", *_packing("rate_2", {"rate_2": 2}), 740),
        ("rebate", *_rebate("unit * unit"), 847),
    )
