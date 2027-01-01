"""Time-weighted comparisons of two rounded production schedules.

The counters can track deliveries or declining inventories. Some schedules
differ on just one tick per long cycle. Others drift through a tie near
the horizon. The weights exercise both x squared times the first count
and x times the square of that count.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    left = "((a*x + b)//d)"
    right = "((c*x + e)//f)"
    shift = rng.randint(1, 8)
    charges = (
        (f"w*(x + {shift})*{left}", None),
        (f"w*x**2*{left}", f"-x*{left}"),
        (f"w*x*{left}**2", None),
        (f"x*{left}*(w - x)", f"x*({left} + w)"),
        (f"(x + w)*x*{left}", f"x*{left}**2"),
        (f"x*{left}*({left} - w)", None),
        (f"w*x*{left}*(x - {left})", f"x*{left}"),
        (f"x*{left}*(x + {left}) - w*x*{left}", None),
    )
    for index, (pay, other) in enumerate(charges):
        family = index % 4
        scale = (2, 3, 5, 7)[family]
        sign = 1 if family in (0, 2) else -1
        for j, op in enumerate(("<", "<=", "==", "!=", ">=", ">")):
            direction = -1 if op in ("<", ">=") else 1
            # A denominator of scale*q + 1 keeps the full period of the
            # fractional part. Adjacent q values give slopes 1/(d*f) apart.
            q = rng.randint(2_000_000, 24_000_000) // scale
            r = q if family < 2 else q + sign * direction
            a, c = sign * q, sign * r
            d, f = scale * q + 1, scale * r + 1
            b = direction * rng.randint(d // 6, d // 4)
            e = -direction * rng.randint(f // 6, f // 4)

            if index == 0:
                n = (0, 1, 2, 8, 31, 80)[j]
            elif index < 4:
                n = rng.randint(24, 80)
            elif family == 0:
                n = 10**15 - j
            elif family == 1:
                n = (10**15 // d - 1) * d + j - 2
            elif family == 2:
                # Stop just before, at, or after the unrounded crossing.
                n = direction * (b * f - e * d) + j - 2
            else:
                n = d * f + j - 2

            if family == 1:
                # Put the isolated disagreement on one of the last two ticks.
                tick = n - 1 - j % 2
                edge = (-a * (tick % d)) % d
                b, e = (edge, edge - 1) if direction > 0 else (edge - 1, edge)

            guard = f"{left} {op} {right}"
            if other is None:
                source = f"sum({pay} for x in range(n) if {guard})"
            else:
                source = f"sum({pay} if {guard} else {other} for x in range(n))"
            yield source, dict(n=n, a=a, b=b, d=d, c=c, e=e, f=f, w=rng.randint(2, 45))
