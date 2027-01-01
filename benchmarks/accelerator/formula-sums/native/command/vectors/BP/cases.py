"""Repeat the left floor in linear, quadratic and cubic charges.

Each comparison and charge has a short and a long range. The two forms
alternate between a filter and an explicit alternative. The last charge
cancels its pure cubic term while keeping a mixed cubic.
"""

from random import Random


def _lines(rng, kind):
    d = rng.randint(2, 19)
    b = rng.randint(-2 * d, 2 * d)
    if kind == 0:
        return 1, b, d, 1, b + 1, d
    if kind == 1:
        return -1, b, d, -1, b - 1, d
    if kind == 2:  # Identical values despite different denominators.
        return -2, b, d, -4, 2 * b, 2 * d
    if kind == 3:  # Opposite slopes meet at an exact zero.
        pivot = rng.randint(3, 47)
        return 1, -pivot, d, -1, pivot, d + 1
    if kind == 4:  # The slopes differ by 1 / (d * (d + 1)).
        return d - 1, b, d, d, b - 1, d + 1
    return 0, -d - 1, d, -1, b, d


def cases(seed):
    rng = Random(seed)
    q = "((a*x+b)//d)"
    charges = (
        (f"{q} + {q} - x", f"x - {q} - {q}"),
        (f"{q}*({q} - 1) + x*{q}", f"{q}**2 - {q}"),
        (f"{q}**3 - {q}**2 + {q}", f"{q}*{q}*{q}"),
        (f"(x - {q})**3 + (x + {q})**2", f"x*{q}*(x + {q})"),
        (f"({q} - x)*({q} + x)*{q} - {q}**3", f"{q}**3 - x*{q}**2"),
    )
    for i, (pay, other) in enumerate(charges):
        for j, op in enumerate(("<", "<=", "==", "!=", ">=", ">")):
            guard = f"{q} {op} ((c*x+e)//f)"
            small = (0, 1, 2, 79, 80)[i] if j == 0 else rng.randint(3, 78)
            large = 10**15 - i if j == 0 else 10**rng.randint(3, 14) + rng.randint(-5, 5)
            for k, n in enumerate((small, large)):
                a, b, d, c, e, f = _lines(rng, (i + j) % 6)
                if (i + j // 3 + k) % 2:
                    source = f"sum({pay} if {guard} else {other} for x in range(n))"
                else:
                    source = f"sum({pay} for x in range(n) if {guard})"
                yield source, dict(n=n, a=a, b=b, d=d, c=c, e=e, f=f)
