"""Blank divider widths along a gallery wall, measured in millimetres."""

from random import Random


SOURCE = (
    "sum((feature_mm if core_a*x*x + core_b*x + core_c <= 0 else "
    "(middle_mm if ring_a*x*x + ring_b*x + ring_c < 0 else standard_mm)) "
    "+ (peak_mm - fall_mm*(x - door)*(x - door) "
    "if entry_a*x*x + entry_b*x + entry_c > 0 else 0) for x in range(n))"
)


def generate(seed, n):
    """Supply a flat set of integer coefficients and spacing allowances."""
    rng = Random(seed)
    span = max(0, n - 1)
    # The viewing bench faces a central joint. Position and sightline
    # radii scale with wall length. All distances are in metres.
    centre = span * rng.randint(42, 58) // 100
    depth = 1 + span * rng.randint(3, 6) // 100
    near = 2 + span * rng.randint(8, 12) // 100
    far = 3 + span * rng.randint(20, 27) // 100
    origin_sq = centre * centre + depth * depth

    # A short taper opens up the first few joints near the entrance.
    door = rng.randint(0, min(5, span))
    radius = rng.randint(2, 5)
    fall = rng.randint(1, 3)
    standard = rng.randrange(25, 51, 5)
    middle = standard + rng.randrange(10, 31, 5)
    feature = middle + rng.randrange(20, 56, 5)

    return {
        "n": n,
        "feature_mm": feature,
        "middle_mm": middle,
        "standard_mm": standard,
        "core_a": 1,
        "core_b": -2 * centre,
        "core_c": origin_sq - near * near,
        "ring_a": 1,
        "ring_b": -2 * centre,
        "ring_c": origin_sq - far * far,
        "door": door,
        "peak_mm": fall * radius * radius,
        "fall_mm": fall,
        "entry_a": -1,
        "entry_b": 2 * door,
        "entry_c": radius * radius - door * door,
    }


def direct(params):
    """Total the reserved width by visiting every proposed joint."""
    n = params["n"]
    feature_mm = params["feature_mm"]
    middle_mm = params["middle_mm"]
    standard_mm = params["standard_mm"]
    core_a = params["core_a"]
    core_b = params["core_b"]
    core_c = params["core_c"]
    ring_a = params["ring_a"]
    ring_b = params["ring_b"]
    ring_c = params["ring_c"]
    door = params["door"]
    peak_mm = params["peak_mm"]
    fall_mm = params["fall_mm"]
    entry_a = params["entry_a"]
    entry_b = params["entry_b"]
    entry_c = params["entry_c"]
    return sum(
        (feature_mm if core_a*x*x + core_b*x + core_c <= 0 else
         (middle_mm if ring_a*x*x + ring_b*x + ring_c < 0 else standard_mm))
        + (peak_mm - fall_mm*(x - door)*(x - door)
           if entry_a*x*x + entry_b*x + entry_c > 0 else 0)
        for x in range(n)
    )
