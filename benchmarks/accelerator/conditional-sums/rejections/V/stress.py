"""Coefficient positions in two synthetic price schedules."""


SINGLE = (
    "sum((rate*x + fee if bend*x*x + slope*x + shift <= 0 else cap) "
    "for x in range(n))"
)
NESTED = (
    "sum((cap if bend*x*x + slope*x + shift < 0 else "
    "(rate*x + fee if bend*x*x + tail*x + bias == 0 else fee)) "
    "for x in range(n))"
)


def _single():
    return dict(n=8, bend=1, slope=-5, shift=6, rate=3, fee=2, cap=20)


def _nested():
    return dict(n=9, bend=1, slope=-6, shift=8, tail=-2, bias=1, rate=3, fee=2, cap=20)


def _without(params, name):
    del params[name]
    return params


def cases():
    return (
        ("leadlinear",
         "sum((rate*x + fee if bend*x*x + bend*x + shift <= 0 else cap) "
         "for x in range(n))",
         _without(_single(), "slope")),
        ("leadconstant",
         "sum((cap if bend*x*x + slope*x + shift < 0 else "
         "(rate*x + fee if bend*x*x + tail*x + bend == 0 else fee)) "
         "for x in range(n))",
         _without(_nested(), "bias")),
        ("linearconstant",
         "sum((rate*x + fee if bend*x*x + slope*x + slope <= 0 else cap) "
         "for x in range(n))",
         _without(_single(), "shift")),
        ("indexconstant",
         "sum((cap if bend*x*x + slope*x + shift < 0 else "
         "(rate*x + fee if bend*x*x + tail*x + x == 0 else fee)) "
         "for x in range(n))",
         _without(_nested(), "bias")),
        ("wrongfactor",
         "sum((rate*x + fee if bend*x*x + slope*rate + shift <= 0 else cap) "
         "for x in range(n))",
         _single()),
        ("compound",
         "sum((cap if bend*x*x + slope*x + shift < 0 else "
         "(rate*x + fee if bend*x*x + (tail+fee)*x + bias == 0 else fee)) "
         "for x in range(n))",
         _nested()),
        ("rightname",
         "sum((rate*x + fee if bend*x*x + slope*x + shift <= threshold else cap) "
         "for x in range(n))",
         dict(_single(), threshold=0)),
        ("overlimit", NESTED, dict(_nested(), tail=-(10**30) - 1)),
    )


def positive():
    return (
        ("straight", SINGLE, _single(), 139),
        ("tiered", NESTED, _nested(), 39),
    )
