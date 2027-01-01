"""Net charges from subtracting two bills for the same number of whole packs.

Some bills cancel exactly even though they use different factorizations.
Others leave a time charge, a pack charge, or a product of the two.
Each formula uses one floor and repeats it wherever a pack count is needed.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    q = "((a*x+b)//d)"
    for i in range(4):
        d = rng.randint(5, 29)
        # Rising, falling, constant and exactly affine rounded counts.
        a, b = (
            (d - 1, 1 - d),
            (-d - 1, d + 1),
            (0, -d - 1),
            (2 * d, 2 * d - 1),
        )[i]
        k = 2 + 3 * i + rng.randrange(3)
        high = 10**6 - k
        bills = (
            f"{k}*{q} - {q}*{k}",
            f"({q}+x)*{k} - ({k}*{q}+x)",
            f"({q}+{k})**2 - ({q}**2+{2*k}*{q}+{k*k})",
            f"({q}+{k})*({q}-{k}) - ({q}**2-{k*k}+x)",
            f"({q}-{k}*x)**3 - ({q}**3-{3*k}*x*{q}**2+{3*k*k}*x**2*{q}-{k**3}*x**3)",
            f"({q}+x+{k})**3 - (x+{q}+{k-1})**3",
            f"({q}**2+x)*{k} - ({k}*{q}**2+{k}*x-{q})",
            f"({high}*x*{q}**2+{k}) - ({high-1}*{q}*x*{q}+{k})",
        )
        short = (0, 1, 2, d - 1, d, d + 1, 2 * d - 1, 80)
        edge = 10**15 // d * d
        long = (
            10**15, edge - 1, edge, edge - d + 1,
            10**12 + d, 10**13 - 1, 10**14 + 1, edge - d - 1,
        )
        for j, bill in enumerate(bills):
            pos = (j + 2 * i) % len(bills)
            # Test both divisor spellings at both scales across the batch.
            for side, n in enumerate((short[pos], long[pos])):
                params = {"n": n, "a": a, "b": b}
                if (i + j + side) % 2:
                    amount = bill.replace("//d", f"//{d}")
                else:
                    amount = bill
                    params["d"] = d
                yield f"sum({amount} for x in range(n))", params
