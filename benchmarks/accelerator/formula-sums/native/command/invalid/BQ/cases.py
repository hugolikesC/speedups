"""Reject noncanonical spellings of small integer literals.

Spreadsheet exports can pad a field with zeros or display an integer
using a decimal point or exponent. Separators and base prefixes also
fall outside the formula's decimal syntax. Each expression contains one
such literal, including examples where its value would never be needed.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(8, 64)
    h = rng.randint(3, 17)
    digit = rng.randint(2, 9)
    price = rng.randint(20, 99)
    padded = f"{price:04d}"

    # The coefficient would fit easily if its spelling were accepted.
    for literal in (
        "00", padded, f"{price:022d}", f"{digit}_{price}",
        f"{price}.0", f"{digit}.", f"{digit}e2", f"{digit}E+1",
        f"{price:#b}", f"{price:#o}", f"{price:#x}",
    ):
        yield f"sum({literal} * x + 1 for x in range(n))", {"n": n}

    yield f"sum(-{padded} + x for x in range(n))", {"n": n}
    yield f"sum(x * (+0{digit}) for x in range(n))", {"n": n}
    yield "sum(x ** 02 for x in range(n))", {"n": n}
    yield "sum((x - 1) ** 03 for x in range(n))", {"n": n}

    yield f"sum(((x + 1) // 0{digit}) for x in range(n))", {"n": n}
    yield f"sum(x * ((x + {padded}) // 5) for x in range(n))", {"n": n}
    yield f"sum(1 for x in range(n) if x < {padded})", {"n": n}
    yield (
        f"sum(x if ((x + 1) // 11) == ((x + 1) // 0{digit}) else 1 for x in range(n))",
        {"n": n},
    )
    yield (
        f"sum(x + y for x in range(n) for y in range(h) if x + 0{digit} * y <= 50)",
        {"n": n, "h": h},
    )

    # An empty range, an unused branch and a zero multiplier.
    yield "sum(x + 000 for x in range(n))", {"n": 0}
    yield f"sum(x if x >= 0 else {padded} for x in range(n))", {"n": n}
    yield f"sum(0 * (x + 0{digit}) for x in range(n))", {"n": n}
