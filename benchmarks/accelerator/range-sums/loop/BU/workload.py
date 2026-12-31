"""Total the family ticket quotes for a corner block at a basketball game."""

SOURCE = "sum(bundle + adult * (divider - first) + junior * (last - divider - 1) for row in range(n) for last in range(row + 2) for divider in range(last) for first in range(divider + 1))"


def generate(seed, n):
    """Choose extra ticket prices and a discount on the first pair in cents."""
    catalogue, a = divmod(seed * 149, 21)
    catalogue, j = divmod(catalogue, 13)
    _, discount = divmod(catalogue, 7)
    adult = 1800 + 100 * a
    junior = 650 + 50 * j
    bundle = adult + junior - 100 - 50 * discount
    return {"n": n, "bundle": bundle, "adult": adult, "junior": junior}


def direct(params):
    n = params["n"]
    bundle = params["bundle"]
    adult = params["adult"]
    junior = params["junior"]
    return sum(bundle + adult * (divider - first) + junior * (last - divider - 1) for row in range(n) for last in range(row + 2) for divider in range(last) for first in range(divider + 1))


def specialist(params):
    """Count bundles and extras by selecting boundaries between seats."""
    n = params["n"]
    span = n * (n + 3)
    # span * (span + 2) is n * (n+1) * (n+2) * (n+3).
    # Each booking uses one bundle. Each category has C(n+3,5) extras.
    charge = 5 * params["bundle"] + (n - 1) * (params["adult"] + params["junior"])
    return span * (span + 2) * charge // 120
