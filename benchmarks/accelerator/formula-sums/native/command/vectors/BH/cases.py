"""Quadratic charges for deviations from a packing schedule.

The period index x is measured relative to a shifted delivery date. The
rounded line counts complete packs relative to a target, so it can fall
below zero. Repeated counts in one charge use the same date and rounding.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    lead = rng.randint(2, 7)
    dates = (
        "(x + shift)", "(x - shift)",
        f"(x + shift + {lead})", f"(x - shift - {lead})",
        "(x + 2*shift)", "(x - 2*shift)",
    )
    charges = (
        "price*({t} - {q})**2",
        "{t}**2 + price*{t}*{q}",
        "({t} + {q})*({t} - {q}) + price*{q}",
        "({q} - price*{t})**2",
        "{t}*({t} + {q}) + price*{q}**2",
        "({t} - price)*({t} + price) - {q}*{t}",
        "{q}*({q} - 2*{t}) + {t}**2 + price",
        "price*({t} + {q})**2 - {q}**2",
    )
    for i, date in enumerate(dates):
        for j, charge in enumerate(charges):
            if (i + j) % 2 == 0:
                n = (0, 1, rng.randint(2, 79), 80)[(i // 2 + j // 2) % 4]
            else:
                n = 10**15 if j < 2 else rng.randint(10**12, 10**15)
            params = {
                "n": n,
                "shift": rng.randint(1, 10),
                "step": 0 if i == 0 and j >= 6 else rng.randint(-6, 6),
                "base": rng.randint(-20, 20),
                "price": rng.randint(2, 9),
            }
            size = rng.randint(2, 19)
            if (i + 2*j) % 3:
                params["size"] = size
                divisor = "size"
            else:
                divisor = str(size)
            packs = f"((step*{date} + base)//{divisor})"
            amount = charge.format(t=date, q=packs)
            yield f"sum({amount} for x in range(n))", params
