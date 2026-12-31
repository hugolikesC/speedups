"""Invoice for a passenger consist moving through a cleaning bay."""

from random import Random


SOURCE = (
    "sum(wash + (cab_fee if end_a*x*x + end_b*x + end_c == 0 else "
    "(cafe_fee if meal_a*x*x + meal_b*x + meal_c <= 0 else 0)) "
    "+ (hold_rate * minutes * (x + wait_c) if wait_a*x*x + wait_b*x + wait_c > 0 else 0) "
    "for x in range(n))"
)


def generate(seed, n):
    """Select a service layout, a cycle length and rates in cents."""
    rng = Random(2 * seed if seed >= 0 else -2 * seed - 1)
    if n >= 3:
        # A catering coach near the middle may have an adjacent dining car.
        first = rng.randrange(max(1, n // 2 - 1), min(n - 1, n // 2 + 2))
        last = min(n - 2, first + rng.randrange(2))
    else:
        # Both possible car positions are already covered by the cab rule.
        first = last = 0

    return {
        "n": n,
        "wash": rng.randrange(2400, 6100, 100),
        "cab_fee": rng.randrange(550, 1450, 50),
        "cafe_fee": rng.randrange(1600, 3400, 100),
        "minutes": rng.choice((6, 8, 10, 12)),
        "hold_rate": rng.randint(4, 15),
        # End cars are the zeros of x times (x - (n - 1)).
        "end_a": 1,
        "end_b": 1 - n,
        "end_c": 0,
        "meal_a": 1,
        "meal_b": -(first + last),
        "meal_c": first * last,
        # The first few cycles of waiting are included in the wash price.
        "wait_a": 0,
        "wait_b": 1,
        "wait_c": -rng.randint(1, 4),
    }


def direct(params):
    n = params["n"]
    wash = params["wash"]
    cab_fee = params["cab_fee"]
    cafe_fee = params["cafe_fee"]
    minutes = params["minutes"]
    hold_rate = params["hold_rate"]
    end_a = params["end_a"]
    end_b = params["end_b"]
    end_c = params["end_c"]
    meal_a = params["meal_a"]
    meal_b = params["meal_b"]
    meal_c = params["meal_c"]
    wait_a = params["wait_a"]
    wait_b = params["wait_b"]
    wait_c = params["wait_c"]
    return sum(
        wash + (cab_fee if end_a*x*x + end_b*x + end_c == 0 else
                (cafe_fee if meal_a*x*x + meal_b*x + meal_c <= 0 else 0))
        + (hold_rate * minutes * (x + wait_c) if wait_a*x*x + wait_b*x + wait_c > 0 else 0)
        for x in range(n)
    )
