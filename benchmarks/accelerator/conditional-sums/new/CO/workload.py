"""Weekly shelf frontage rent for a mixed-height retail aisle."""

SOURCE = (
    "sum((bay_cm if gate_a*x*x + gate_b*x + gate_c != 0 else 0) * "
    "(low_rows if tier_a*x*x + tier_b*x + tier_c < 0 else tall_rows) * "
    "(premium if view_a*x*x + view_b*x + view_c <= 0 else regular) "
    "for x in range(n))"
)


def generate(seed, n):
    """Select a store layout and tariff in cents per centimetre per week."""
    if not 0 <= n <= 10**15:
        raise ValueError("unsupported aisle length")
    transition = n * (36 + seed % 23) // 100
    gate = n * (73 - seed % 43) // 100 if n >= 4 else n
    # The promotional stand projects onto one bay centre. All distances
    # in the floor plan use one bay width as the unit.
    centre = n * (35 + seed % 31) // 100
    offset = 1 + n // (20 + seed % 7)
    radius = offset + 1 + n // (10 + seed % 6)
    return {
        "n": n,
        "bay_cm": (60, 75, 90, 100)[seed % 4],
        "low_rows": 2 + seed % 2,
        "tall_rows": 4 + seed % 3,
        "regular": 3 + seed % 3,
        "premium": 7 + seed % 5,
        "gate_a": 0, "gate_b": 1, "gate_c": -gate,
        "tier_a": 0, "tier_b": 1, "tier_c": -transition,
        "view_a": 1, "view_b": -2 * centre,
        "view_c": centre * centre + offset * offset - radius * radius,
    }


def direct(params):
    n = params["n"]
    bay_cm = params["bay_cm"]
    low_rows, tall_rows = params["low_rows"], params["tall_rows"]
    regular, premium = params["regular"], params["premium"]
    gate_a, gate_b, gate_c = params["gate_a"], params["gate_b"], params["gate_c"]
    tier_a, tier_b, tier_c = params["tier_a"], params["tier_b"], params["tier_c"]
    view_a, view_b, view_c = params["view_a"], params["view_b"], params["view_c"]
    return sum((bay_cm if gate_a*x*x + gate_b*x + gate_c != 0 else 0) *
               (low_rows if tier_a*x*x + tier_b*x + tier_c < 0 else tall_rows) *
               (premium if view_a*x*x + view_b*x + view_c <= 0 else regular)
               for x in range(n))
