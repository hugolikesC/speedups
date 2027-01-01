"""Parameter lists left out of sync after editing a pricing formula.

Each formula comes first with one required name missing, then with every
required name and one obsolete field. Empty ranges, unused branches and
terms that cancel still require all names in the source.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(4, 18)
    h = rng.randint(2, 9)
    rate = rng.randint(5, 40)
    tier = f"rate_{rng.randint(100, 999)}"

    # Each row specifies the formula, complete inputs, omitted name and stale name.
    rows = (
        ("sum(rate * x for x in range(n))",
         dict(n=n, rate=rate), "n", "h"),
        ("sum(rate * (x + y) for x in range(n) for y in range(h))",
         dict(n=n, h=h, rate=rate), "h", "height"),
        ("sum(base + step * x for x in range(n))",
         dict(n=0, base=rate, step=3), "step", "increment"),
        ("sum(rush if x >= cutoff else base for x in range(n))",
         dict(n=n, cutoff=n, rush=rate + 5, base=rate), "rush", "Rush"),
        ("sum(base + (credit - credit) * x for x in range(n))",
         dict(n=n, base=rate, credit=2), "credit", "discount"),
        ("sum((x + 1)**2 for x in range(n) if x + lag < limit)",
         dict(n=n, lag=1, limit=h), "limit", "ceiling"),
        ("sum(rate * ((x + 3)//pack) for x in range(n))",
         dict(n=n, rate=rate, pack=h), "pack", "size"),
        ("sum(((x + pad)//4) + ((x + pad)//4)**2 for x in range(n))",
         dict(n=n, pad=h), "pad", "padding"),
        ("sum(rate for x in range(n) if ((2*x + 1)//4) <= ((x + lead)//3))",
         dict(n=n, rate=rate, lead=h), "lead", "offset"),
        ("sum(x + y for x in range(n) for y in range(h) if x >= start and x + y < stop)",
         dict(n=n, h=0, start=1, stop=n), "stop", "end"),
        (f"sum(rate + {tier} * x for x in range(n))",
         {"n": n, "rate": rate, tier: h}, tier, tier + "_old"),
    )
    for source, params, required, obsolete in rows:
        incomplete = params.copy()
        value = incomplete.pop(required)
        yield source, incomplete
        yield source, {**params, obsolete: value}
