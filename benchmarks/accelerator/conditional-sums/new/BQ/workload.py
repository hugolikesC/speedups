"""Daily demand from a street lighting cabinet with two lamp groups."""

from random import Random


SOURCE = (
    "sum(cabinet + ((crossings*full_w + street*(low_w if quiet_a*x*x + quiet_b*x + quiet_c > 0 else full_w)) "
    "if sun_a*x*x + sun_b*x + dark_c >= 0 else ((crossings + street)*edge_w "
    "if sun_a*x*x + sun_b*x + edge_c > 0 else 0)) for x in range(n))"
)


def generate(seed, n):
    rng = Random(seed)
    dark_percent = rng.randint(58, 68)
    edge_percent = rng.randint(74, 81)

    # A slot midpoint has daylight score (2*x+1)*(2*n-2*x-1).
    # Round the inclusive threshold down and the strict threshold up.
    dark = dark_percent * n * n // 100
    edge = (edge_percent * n * n + 99) // 100

    # Quiet hours cover whole slots on either side of midnight.
    first_normal = n * rng.randint(150, 230) // 1440
    last_normal = n - 1 - n * rng.randint(45, 105) // 1440
    return {
        "n": n,
        "cabinet": rng.randint(5, 12),
        "street": rng.randint(24, 84),
        "crossings": rng.randint(2, 9),
        "full_w": rng.randint(58, 76),
        "low_w": rng.randint(28, 40),
        "edge_w": rng.randint(12, 22),
        "sun_a": 4,
        "sun_b": 4 - 4 * n,
        "dark_c": dark + 1 - 2 * n,
        "edge_c": edge + 1 - 2 * n,
        "quiet_a": 1,
        "quiet_b": -(first_normal + last_normal),
        "quiet_c": first_normal * last_normal,
    }


def direct(params):
    n = params["n"]
    cabinet = params["cabinet"]
    street = params["street"]
    crossings = params["crossings"]
    full_w = params["full_w"]
    low_w = params["low_w"]
    edge_w = params["edge_w"]
    sun_a = params["sun_a"]
    sun_b = params["sun_b"]
    dark_c = params["dark_c"]
    edge_c = params["edge_c"]
    quiet_a = params["quiet_a"]
    quiet_b = params["quiet_b"]
    quiet_c = params["quiet_c"]
    return sum(cabinet + ((crossings*full_w + street*(low_w if quiet_a*x*x + quiet_b*x + quiet_c > 0 else full_w)) if sun_a*x*x + sun_b*x + dark_c >= 0 else ((crossings + street)*edge_w if sun_a*x*x + sun_b*x + edge_c > 0 else 0)) for x in range(n))
