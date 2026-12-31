"""Projected theatre window receipts from one two-seat order per session."""

from random import Random


SOURCE = (
    "sum((early_half if early_a*x*x + early_b*x + early_c < 0 else "
    "(rush_half if rush_a*x*x + rush_b*x + rush_c <= 0 else regular_half)) "
    "* (3 if offer_a*x*x + offer_b*x + offer_c >= 0 else 4) "
    "+ (0 if waiver_a*x*x + waiver_b*x + waiver_c == 0 else order_fee) "
    "for x in range(n))"
)


def generate(seed, n):
    if type(n) is not int or type(seed) is not int:
        raise TypeError("integer seed and session count required")
    if not 0 <= n <= 10**15:
        raise ValueError("session count out of range")

    rng = Random(seed)
    last = max(0, n - 1)
    early_limit = n * rng.randint(15, 29) // 100
    rush_start = n - min(n, max(1, n * rng.randint(8, 17) // 100))
    begin = last * rng.randint(20, 70) // 100
    finish = begin + last * rng.randint(7, 19) // 100
    regular = 50 * rng.randint(24, 60)
    return {
        "n": n,
        "regular_half": regular,
        "early_half": regular - 50 * rng.randint(2, 6),
        "rush_half": regular - 50 * rng.randint(8, 14),
        "order_fee": rng.choice((100, 150, 200, 250, 300)),
        "early_a": 0, "early_b": 1, "early_c": -early_limit,
        "rush_a": 0, "rush_b": -1, "rush_c": rush_start,
        # The companion offer includes both dates of the promotion.
        "offer_a": -1, "offer_b": begin + finish, "offer_c": -begin * finish,
        # Opening and closing sessions waive the fee once per order.
        "waiver_a": 1, "waiver_b": -last, "waiver_c": 0,
    }


def direct(params):
    n = params["n"]
    regular_half = params["regular_half"]
    early_half = params["early_half"]
    rush_half = params["rush_half"]
    order_fee = params["order_fee"]
    early_a, early_b, early_c = params["early_a"], params["early_b"], params["early_c"]
    rush_a, rush_b, rush_c = params["rush_a"], params["rush_b"], params["rush_c"]
    offer_a, offer_b, offer_c = params["offer_a"], params["offer_b"], params["offer_c"]
    waiver_a, waiver_b, waiver_c = params["waiver_a"], params["waiver_b"], params["waiver_c"]
    return sum((early_half if early_a*x*x + early_b*x + early_c < 0 else
                (rush_half if rush_a*x*x + rush_b*x + rush_c <= 0 else regular_half))
               * (3 if offer_a*x*x + offer_b*x + offer_c >= 0 else 4)
               + (0 if waiver_a*x*x + waiver_b*x + waiver_c == 0 else order_fee)
               for x in range(n))
