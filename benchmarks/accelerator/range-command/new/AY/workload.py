"""Sales index points across campaign lengths and channel exposure counts."""

from random import Random


SOURCE = "sum(base + trend * day - fatigue * prior for day in range(n) for store in range(day + 2) for web in range(day + 2) for prior in range(store + web))"


def generate(seed, n):
    rng = Random(seed)
    return {
        "n": n,
        "base": rng.randint(30, 90),
        "trend": rng.randint(-3, 5),
        "fatigue": rng.randint(1, 6),
    }


def direct(params):
    n = params["n"]
    base = params["base"]
    trend = params["trend"]
    fatigue = params["fatigue"]
    return sum(base + trend * day - fatigue * prior for day in range(n) for store in range(day + 2) for web in range(day + 2) for prior in range(store + web))


def specialist(params):
    n = params["n"]
    # For length d the sum of the two exposure counts over all pairs is
    # d*(d+1)^2. Sum this quantity and its product with d for d = 1..n.
    factor = n * (n + 1) * (n + 2)
    contacts = factor * (3 * n + 5) // 12
    weighted = factor * (3 * n * (n + 2) + 1) // 15
    # The prior counts across e contacts sum to e choose 2.
    pairs = (7 * weighted - 4 * contacts) // 12
    return (params["base"] * contacts + params["trend"] * (weighted - contacts)
            - params["fatigue"] * pairs)
