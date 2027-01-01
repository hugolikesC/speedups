"""Compare rounded lines on the same inputs under complementary tie tests."""

from random import Random


def cases(seed):
    """Exercise periodic ties, signed crossings and both ends of a half-open range."""
    rng = Random(seed)
    z = "((a*x + b)//d)"
    right = "((c*x + e)//f)"
    for large in (False, True):
        limit = 10**15 if large else 80
        s = rng.randint(2, 7)
        t = rng.randint(1, 12)
        d = rng.randint(3, 12)
        f = d + 1
        pivot = limit // (2*d + 1)

        # Each row supplies two (slope, offset, divisor) triples and two charges.
        rows = (
            # Identical rational lines, a full slot apart, and equal floors
            # despite unequal numerators on the finer grid.
            ((-s, t, d, -3*s, 3*t, 3*d), f"k + {z}", "x - k"),
            ((s, t, d, s, t+d, d), f"k*x - {z}", f"{z}**2"),
            ((1, 0, d, 2, 1, 2*d), f"k + (x - {z})**3", "x**2"),
            # A single exceptional residue per period, with both signs of slope.
            ((-1, t, d, -1, t+1, d), f"k*{z}**2 + x", f"x*{z}"),
            ((1, -t, d, 1, d-1-t, d), f"x**2*{z} - k", "k + 1"),
            ((2, -1, 2*d, 2, 0, 2*d), f"k - x*{z}**2", f"{z} - 2"),
            # Constant negative floors, an initial plateau and a tie at zero.
            ((0, -1, d, 0, -f, f), f"x**3 + k*{z}", "1"),
            ((0, -1, d, -1, -1, f), f"k*x + {z}**3", f"{z} + x"),
            ((-1, 0, d, 1, 0, f), f"k - {z}", "k*x**2"),
            # Adjacent rational slopes and a crossing on opposite slopes.
            ((d-1, t, d, d, t, f), f"k*(x + {z})**2", f"{z}**3"),
            ((-d, -t, f, 1-d, -t, d), f"k + x*{z}", f"(x - {z})**2"),
            ((-s, t, d, s, -t, f), f"k + {z}*({z} - x)", "2*x + 1"),
            # Tie only at pivot, only at the final index, just beyond the
            # range, or throughout exactly the final f positions.
            ((1, -pivot, d, -1, pivot, d), f"k + x + {z}", "x - 1"),
            ((-1, 0, 1, 0, 1-limit, 1), f"k + x**3 - {z}", "k + x"),
            ((0, 0, 1, 1, -limit, 1), "k - x**2", f"x + {z}"),
            ((0, 0, 1, 1, f-limit, f), "k + x**2", f"{z} - x"),
        )
        for i, (lines, pay, other) in enumerate(rows):
            if i >= 12:
                n = limit
            elif not large and i < 2:
                n = i
            else:
                n = rng.randint(10**9 if large else 2, limit)
            params = dict(zip(("a", "b", "d", "c", "e", "f"), lines))
            params.update(n=n, k=rng.choice((-1, 1)) * rng.randint(1, 13))
            for op in ("==", "!="):
                guard = f"{z} {op} {right}"
                if (i + large) % 2:
                    source = f"sum({pay} if {guard} else {other} for x in range(n))"
                else:
                    source = f"sum({pay} for x in range(n) if {guard})"
                yield source, params.copy()
