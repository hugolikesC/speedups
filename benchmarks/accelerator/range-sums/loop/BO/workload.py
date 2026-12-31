"""Total displayed discount in cents across feasible cafe punch-card states."""


SOURCE = "sum((drinks - specials) * regular + specials * premium + pastries * bakery for drinks in range(n) for specials in range(drinks + 1) for pastries in range(2 * specials + 1))"


def generate(seed, n):
    """Choose one of 64 synthetic combinations of whole-cent rewards."""
    regular = (5, 6, 8, 10)[seed & 3]
    return {
        "n": n,
        "regular": regular,
        "premium": regular + 2 + ((seed >> 2) & 3),
        "bakery": 1 + ((seed >> 4) & 3),
    }


def direct(params):
    n = params["n"]
    regular = params["regular"]
    premium = params["premium"]
    bakery = params["bakery"]
    return sum((drinks - specials) * regular + specials * premium + pastries * bakery
               for drinks in range(n)
               for specials in range(drinks + 1)
               for pastries in range(2 * specials + 1))


def specialist(params):
    n = params["n"]
    # For s specialty drinks the 2s+1 possible pastry counts average s.
    # The total numbers of specialty and pastry punches therefore coincide.
    paired = params["premium"] + params["bakery"]
    above = n + 1
    return n * (n - 1) * above * (n * params["regular"] + 2 * above * paired) // 12
