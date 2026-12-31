"""Packing charges for a numbered dispatch run, in whole cents."""

from random import Random


SOURCE = (
    "sum(carton + (reinforced if fragile_a*x*x + fragile_b*x + fragile_c <= 0 else standard) "
    "* (bulk_rate if tier_a*x*x + tier_b*x + tier_c >= 0 else first_rate) "
    "+ (sleeve if gift_a*x*x + gift_b*x + gift_c < 0 else 0) for x in range(n))"
)


def generate(seed, n):
    """Choose two item runs and a volume break in the packing agreement."""
    rng = Random(2 * seed if seed >= 0 else -2 * seed - 1)
    first_fragile = n * rng.randint(8, 27) // 100
    last_fragile = n * rng.randint(62, 77) // 100
    first_gift = n * rng.randint(34, 57) // 100
    last_gift = n * rng.randint(78, 96) // 100
    threshold = (n * rng.randint(38, 58) + 99) // 100
    standard = rng.randint(1, 2)
    first_rate = rng.randint(5, 12)
    return {
        "n": n,
        "carton": rng.randint(28, 90),
        "standard": standard,
        "reinforced": standard + rng.randint(1, 3),
        "first_rate": first_rate,
        "bulk_rate": first_rate - rng.randint(1, 3),
        "sleeve": rng.randint(12, 40),
        # Include the two fragile endpoints themselves.
        "fragile_a": 1,
        "fragile_b": -(first_fragile + last_fragile),
        "fragile_c": first_fragile * last_fragile,
        # The first discounted parcel has index threshold.
        "tier_a": 0,
        "tier_b": 1,
        "tier_c": -threshold,
        # The roots sit just outside the run of gifts.
        "gift_a": 1,
        "gift_b": -((first_gift - 1) + (last_gift + 1)),
        "gift_c": (first_gift - 1) * (last_gift + 1),
    }


def direct(params):
    n = params["n"]
    carton = params["carton"]
    standard = params["standard"]
    reinforced = params["reinforced"]
    first_rate = params["first_rate"]
    bulk_rate = params["bulk_rate"]
    sleeve = params["sleeve"]
    fragile_a = params["fragile_a"]
    fragile_b = params["fragile_b"]
    fragile_c = params["fragile_c"]
    tier_a = params["tier_a"]
    tier_b = params["tier_b"]
    tier_c = params["tier_c"]
    gift_a = params["gift_a"]
    gift_b = params["gift_b"]
    gift_c = params["gift_c"]
    return sum(
        carton
        + (reinforced if fragile_a*x*x + fragile_b*x + fragile_c <= 0 else standard)
        * (bulk_rate if tier_a*x*x + tier_b*x + tier_c >= 0 else first_rate)
        + (sleeve if gift_a*x*x + gift_b*x + gift_c < 0 else 0)
        for x in range(n)
    )
