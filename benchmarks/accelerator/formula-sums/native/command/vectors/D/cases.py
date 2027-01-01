"""Exercise quadratic guards whose roots are exactly one unit apart.

The first four forms have roots at root and root + 1. The last has
roots at root - 1/2 and root + 1/2, leaving one integer strictly inside.
Varying the exclusive stop includes zero, one or both integer roots.
Long ranges also test the effect of isolated changes on a cubic sum.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    ops = ("==", "!=", "<", "<=", ">", ">=")
    guards = (
        "(x - root) * (x - root - 1) {op} 0",
        "1 {op} (2 * (x - root) - 1)**2",
        "(tilt + 1) * x**2 + root * (root + 1) {op} tilt * x**2 + (2 * root + 1) * x",
        "scale * (x - root) {op} scale * (x - root)**2",
        "(2 * x - 2 * root)**2 {op} 1",
    )
    for large in (False, True):
        for form, template in enumerate(guards):
            if large:
                r = rng.randint(9_000_000, 12_000_000)
                sites = (
                    (10**15, r), (r, r), (r + 1, r), (r + 2, r),
                    (10**15 - r, -1), (2 * r, r),
                )
            else:
                m = rng.randint(8, 80)
                sites = (
                    (form, 0), (m, -1), (m, m // 2), (m, m - 2),
                    (m, m - 1), (m, m),
                )

            for i, (n, root) in enumerate(sites):
                guard = template.format(op=ops[(i + form) % len(ops)])
                p = dict(
                    n=n, root=root, rate=rng.randint(1, 5000),
                    fee=rng.randint(1, 99999),
                )
                if form == 2:
                    # Nearly equal quadratic coefficients cancel to one.
                    p["tilt"] = 10**15 - rng.randint(1, 1000)
                elif form == 3:
                    p["scale"] = rng.randint(2, 6)

                pay = "rate * x + fee"
                if large:
                    pay = f"rate * (x + {rng.randint(1, 5)})**3 + fee"
                if (i + 2 * form + large) % 3 == 1:
                    source = f"sum({pay} for x in range(n) if {guard})"
                else:
                    source = f"sum({pay} if {guard} else -fee - x**2 for x in range(n))"
                yield source, p
