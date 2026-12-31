"""Total change in a depot's charges across a grid of dispatch plans."""

from random import Random


SOURCE = (
    "sum(offset + cages * cage_delta + cases * case_delta + bags * bag_delta "
    "+ rush * rush_delta for cages in range(n) for cases in range(cages + 1) "
    "for bags in range(2 * cages + 1) for rush in range(cases + bags + 1))"
)


def generate(seed, n):
    """Return a grid limit and signed changes in cents for one tariff revision."""
    rng = Random(seed)
    return {
        "n": n,
        "offset": rng.randint(-200, 200),
        "cage_delta": rng.randint(-75, 75),
        "case_delta": rng.randint(-35, 35),
        "bag_delta": rng.randint(-20, 20),
        "rush_delta": rng.randint(-30, 30),
    }


def direct(params):
    n = params["n"]
    offset = params["offset"]
    cage_delta = params["cage_delta"]
    case_delta = params["case_delta"]
    bag_delta = params["bag_delta"]
    rush_delta = params["rush_delta"]
    return sum(offset + cages * cage_delta + cases * case_delta + bags * bag_delta
               + rush * rush_delta
               for cages in range(n)
               for cases in range(cages + 1)
               for bags in range(2 * cages + 1)
               for rush in range(cases + bags + 1))


def specialist(params):
    """Sum the five billing quantities using moments of the load counts."""
    n = params["n"]
    # Power sums for cage counts c in [0, n).
    p1 = n * (n - 1) // 2
    p2 = p1 * (2 * n - 1) // 3
    p3 = p1 * p1
    p4 = p2 * (3 * n * (n - 1) - 1) // 5

    # There are B = (c + 1)(2c + 1) loads before selecting rush service.
    # Sum B, cB and c²B over the possible cage counts.
    s0 = 2 * p2 + 3 * p1 + n
    s1 = 2 * p3 + 3 * p2 + p1
    s2 = 2 * p4 + 3 * p3 + p2

    # A load of x cases and y bags appears x + y + 1 times.
    plans = (3 * s1 + 2 * s0) // 2
    cages = (3 * s2 + 2 * s1) // 2
    cases = (5 * s2 + 4 * s1) // 6
    bags = (11 * s2 + 8 * s1) // 6
    rush = (cases + bags) // 2
    return (plans * params["offset"] + cages * params["cage_delta"]
            + cases * params["case_delta"] + bags * params["bag_delta"]
            + rush * params["rush_delta"])
