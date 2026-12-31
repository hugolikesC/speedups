"""Total timing penalty across overlapping caption and reference windows."""

from random import Random


SOURCE = (
    "sum(lag_cost * (end - span) * (end - span) + trim_cost * (ref_end - span) "
    "for ref_end in range(n) for span in range(ref_end + 1) "
    "for end in range(ref_end + span + 1))"
)


def generate(seed, n):
    rng = Random(seed)
    return {"n": n, "lag_cost": rng.randint(1, 9), "trim_cost": rng.randint(1, 30)}


def direct(params):
    n = params["n"]
    lag_cost = params["lag_cost"]
    trim_cost = params["trim_cost"]
    return sum(
        lag_cost * (end - span) * (end - span) + trim_cost * (ref_end - span)
        for ref_end in range(n)
        for span in range(ref_end + 1)
        for end in range(ref_end + span + 1)
    )


def specialist(params):
    n = params["n"]
    square = n * n
    # Sum of the square pyramidal numbers from index zero through n - 1.
    units = square * (square - 1) // 12
    return units * ((n + 1) * params["lag_cost"] + 2 * params["trim_cost"])
