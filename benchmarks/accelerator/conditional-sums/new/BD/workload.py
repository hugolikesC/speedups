"""Weekly opening stock targets for a retailer with seasonal demand."""

from random import Random


SOURCE = (
    "sum((cover + (extra if delay_a*x*x + delay_b*x + delay_c <= 0 else 0)) * "
    "(rush if curve*x*x + trend*x + rush_c > 0 else "
    "(busy if curve*x*x + trend*x + busy_c >= 0 else usual)) for x in range(n))"
)


def generate(seed, n):
    rng = Random(seed)
    usual = rng.randint(8, 36)
    busy = usual + rng.randint(5, 18)
    rush = busy + rng.randint(8, 32)

    # The seasonal score is radius squared minus squared weeks from peak.
    center = n * rng.randint(42, 64) // 100
    season_radius = n * rng.randint(17, 28) // 100
    rush_radius = 1 + n * rng.randint(3, 7) // 100

    # Both endpoints of the delivery slowdown need additional cover.
    first = n * rng.randint(12, 83) // 100
    last = first + n * rng.randint(2, 6) // 100
    return {
        "n": n,
        "usual": usual,
        "busy": busy,
        "rush": rush,
        "cover": rng.randint(1, 3),
        "extra": rng.randint(1, 2),
        "curve": -1,
        "trend": 2 * center,
        "busy_c": season_radius * season_radius - center * center,
        "rush_c": rush_radius * rush_radius - center * center,
        "delay_a": 1,
        "delay_b": -(first + last),
        "delay_c": first * last,
    }


def direct(params):
    n = params["n"]
    usual = params["usual"]
    busy = params["busy"]
    rush = params["rush"]
    cover = params["cover"]
    extra = params["extra"]
    curve = params["curve"]
    trend = params["trend"]
    busy_c = params["busy_c"]
    rush_c = params["rush_c"]
    delay_a = params["delay_a"]
    delay_b = params["delay_b"]
    delay_c = params["delay_c"]
    return sum((cover + (extra if delay_a*x*x + delay_b*x + delay_c <= 0 else 0)) * (rush if curve*x*x + trend*x + rush_c > 0 else (busy if curve*x*x + trend*x + busy_c >= 0 else usual)) for x in range(n))
