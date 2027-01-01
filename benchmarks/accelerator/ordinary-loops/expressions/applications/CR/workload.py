"""Quote a batch of freight deliveries ordered by increasing distance.

Route lengths increase by a fixed number of metres. Deliveries up to and
including the service radius pay the local rate. Longer trips pay the
outlying rate for the entire journey. Rates are in cents per kilometre,
so multiplying by metres gives a total in thousandths of a cent.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_m = rng.randrange(500, 2501, 50)
    step_m = rng.randint(1, 3)
    span_m = max(0, n - 1) * step_m
    radius_m = first_m + span_m * rng.randint(30, 70) // 100
    local_rate = rng.randint(120, 230)
    outlying_rate = local_rate + rng.randint(25, 100)
    return n, first_m, step_m, radius_m, local_rate, outlying_rate


def total(deliveries, first_m, step_m, radius_m, local_rate, outlying_rate):
    return sum(
        (first_m + route * step_m) * local_rate
        if first_m + route * step_m <= radius_m
        else (first_m + route * step_m) * outlying_rate
        for route in range(deliveries)
    )


def check(deliveries, first_m, step_m, radius_m, local_rate, outlying_rate):
    # Price all kilometres at the outlying rate, then deduct the local discount.
    local = min(deliveries, max(0, (radius_m - first_m) // step_m + 1))
    all_m = deliveries * (2 * first_m + (deliveries - 1) * step_m) // 2
    local_m = local * (2 * first_m + (local - 1) * step_m) // 2
    return all_m * outlying_rate - local_m * (outlying_rate - local_rate)
