"""Print costs in cents for a club's seasonal booklet runs."""

from random import Random


SOURCE = "sum(setup + (opening + growth * (issue - branch)) * (cover + sheet_cost * (sheets + issue)) for issue in range(n) for branch in range(issue + 1))"


def generate(seed, n):
    rng = Random(seed)
    return {
        "n": n,
        "setup": rng.randint(250, 1200),
        "opening": rng.randint(25, 150),
        "growth": rng.randint(0, 12),
        "cover": rng.randint(12, 40),
        "sheet_cost": rng.randint(3, 11),
        "sheets": rng.randint(2, 7),
    }


def direct(params):
    n = params["n"]
    setup = params["setup"]
    opening = params["opening"]
    growth = params["growth"]
    cover = params["cover"]
    sheet_cost = params["sheet_cost"]
    sheets = params["sheets"]
    return sum(
        setup + (opening + growth * (issue - branch)) * (cover + sheet_cost * (sheets + issue))
        for issue in range(n)
        for branch in range(issue + 1)
    )


def specialist(params):
    n = params["n"]
    if not n:
        return 0
    opening = params["opening"]
    rate = params["sheet_cost"]
    base = params["cover"] + rate * params["sheets"]
    first = params["setup"] + opening * base
    if n == 1:
        return first

    # Issue i has i+1 branches, with ages 0 through i. Its total is
    # (i+1) * (setup + (opening + growth*i/2) * (base + rate*i)).
    # Sum the cubic and retain the common denominator until the end.
    extra = 8 * opening * rate + params["growth"] * (4 * base + (3 * n - 2) * rate)
    return n * (n + 1) * (12 * first + (n - 1) * extra) // 24
