"""Total person-seconds to carry and set the slabs of a terraced stairway."""

SOURCE = "sum(bedding + climb * (tread + 1) + crossing * slab for flight in range(n) for tread in range(flight + 1) for slab in range(flight + tread + 2))"


def generate(seed, n):
    """Select one synthetic set of labor rates for the whole terrace."""
    crew = seed % 96
    return {
        "n": n,
        "bedding": 45 + 5 * (crew % 16),
        "climb": 2 + (crew // 16) % 2,
        "crossing": 1 + crew // 32,
    }


def direct(params):
    n = params["n"]
    bedding = params["bedding"]
    climb = params["climb"]
    crossing = params["crossing"]
    return sum(bedding + climb * (tread + 1) + crossing * slab for flight in range(n) for tread in range(flight + 1) for slab in range(flight + tread + 2))


def specialist(params):
    """Count placements, risers and sideways moves by summing their powers."""
    n = params["n"]
    pair = n * (n + 1)
    # All three counts have the common factor n(n+1)/24 over the rationals.
    # Keep the denominator until all integer products have been formed.
    units = (12 * (n + 1) * params["bedding"]
             + (n + 2) * (5 * n + 3) * params["climb"]
             + (7 * pair - 2) * params["crossing"])
    return pair * units // 24
