"""Estimate the permit desk's workload at the fictional Paper Moon Fair."""

from random import Random


SOURCE = "sum((plaza if plaza_a*x*x + plaza_b*x + plaza_c <= 0 else street) * (1 if stage_a*x*x + stage_b*x + stage_c > 0 else 2) + (carts if gate_a*x*x + gate_b*x + gate_c == 0 else 0) for x in range(n))"


def generate(seed, n):
    """Lay out the site in units of one numbered section of promenade."""
    rng = Random(0 if seed is None else seed)
    length = max(n - 1, 0)

    def position(low, high):
        return length * rng.randint(low, high) // 100

    # The route is the horizontal axis. A disk with centre (p, d)
    # contains a station when (x-p)**2 + d**2 <= radius**2.
    p = position(40, 45)
    plaza_radius = position(20, 26)
    plaza_offset = position(3, 10)
    s = position(54, 60)
    stage_radius = position(14, 20)
    stage_offset = position(2, 8)
    west = position(3, 9)
    east = length - position(3, 9)
    street = rng.randint(1, 3)
    return {
        "n": n,
        "street": street,
        "plaza": street + rng.randint(1, 4),
        "carts": rng.randint(2, 6),
        "plaza_a": 1,
        "plaza_b": -2 * p,
        "plaza_c": p * p + plaza_offset * plaza_offset - plaza_radius * plaza_radius,
        # Sections on the stage boundary retain both sides.
        "stage_a": -1,
        "stage_b": 2 * s,
        "stage_c": stage_radius * stage_radius - stage_offset * stage_offset - s * s,
        # A shared entrance receives a single allocation of cart permits.
        "gate_a": 1,
        "gate_b": -west - east,
        "gate_c": west * east,
    }


def direct(params):
    n = params["n"]
    street = params["street"]
    plaza = params["plaza"]
    carts = params["carts"]
    plaza_a = params["plaza_a"]
    plaza_b = params["plaza_b"]
    plaza_c = params["plaza_c"]
    stage_a = params["stage_a"]
    stage_b = params["stage_b"]
    stage_c = params["stage_c"]
    gate_a = params["gate_a"]
    gate_b = params["gate_b"]
    gate_c = params["gate_c"]
    return sum(
        (plaza if plaza_a*x*x + plaza_b*x + plaza_c <= 0 else street)
        * (1 if stage_a*x*x + stage_b*x + stage_c > 0 else 2)
        + (carts if gate_a*x*x + gate_b*x + gate_c == 0 else 0)
        for x in range(n)
    )
