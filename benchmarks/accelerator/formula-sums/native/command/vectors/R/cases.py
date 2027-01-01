"""Negative cubic credits on numbered service days.

A qualifying day earns a credit that grows with the day index. Other
days either earn a one-unit credit or are omitted. The cutoffs test
strict and inclusive endpoints, isolated days and two crossings.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    d = rng.randint(2, 9)
    # Rate caps keep every expanded charge coefficient within one million.
    forms = (
        ("-rate * x**3 - 1", 10**6, "x", "cut"),
        (f"rate * (-x)**3 - {d}*x - 1", 10**6, "cut - x", "x"),
        (f"-rate * (x + {d})**3", 1000, "x**2", "cut"),
        (f"-({d} + rate*x) * (x + 1)**2", 499_995, f"(x - {d})**2", "cut"),
        (f"rate * (({d} - x)**3 - {d}**3) - 1", 4000,
         f"(x - {d}) * (x - cut)", "0"),
    )
    for large in (False, True):
        for i, (pay, cap, left, right) in enumerate(forms):
            for j, op in enumerate(("<", "<=", "==", "!=", ">=", ">")):
                if large:
                    n = 10**15 if i == 0 else rng.randint(10**12, 10**15)
                else:
                    n = (0, 1, 2, 3, 8, 80)[j] if i == 0 else rng.randint(15, 80)

                if i == 0:
                    cut = max(0, n - 2)
                elif i == 1:
                    cut = n - 1
                elif i == 2:
                    # Leave one unit of room above the square for rounding tests.
                    root = min(n // 2, 31_622_776)
                    cut = root**2 + rng.choice((-1, 0, 1))
                elif i == 3:
                    cut = 0 if j in (1, 2, 3) else 1
                else:
                    # The expanded guard has constant term d * cut.
                    cut = n // d if large else n - 2

                guard = f"{left} {op} {right}"
                if (i + j + large) % 2:
                    source = f"sum({pay} if {guard} else -1 for x in range(n))"
                else:
                    source = f"sum({pay} for x in range(n) if {guard})"
                rate = cap if j == 2 else rng.randint(1, cap)
                yield source, {"n": n, "rate": rate, "cut": cut}
