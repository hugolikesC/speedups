"""Standing and handling fees for a block of wagons in a rail yard."""

from random import Random


SOURCE = (
    "sum(wagons * (0 if ga*x*x + gb*x + gc < 0 else "
    "(base + rise * (x - grace) if ra*x*x + rb*x + rc <= 0 else ceiling) "
    "+ (extra if pa*x*x + pb*x + pc > 0 else 0)) "
    "+ (crew_fee if ma*x*x + mb*x + mc == 0 else 0) for x in range(n))"
)


def generate(seed, n):
    rng = Random(seed)
    wagons = rng.randint(5, 70)
    grace = rng.randint(4, 16)
    base = rng.randint(40, 125)
    rise = rng.randint(2, 9)
    ceiling = base + rise * rng.randint(12, 48) + rng.randrange(rise)
    center = n * rng.randint(35, 70) // 100
    radius = 1 + n * rng.randint(7, 18) // 100
    return {
        "n": n, "wagons": wagons, "grace": grace,
        "base": base, "rise": rise, "ceiling": ceiling,
        "extra": rng.randint(15, 90), "crew_fee": rng.randint(8000, 35000),
        # The grace period ends at hour grace.
        "ga": 0, "gb": 1, "gc": -grace,
        # Uncapped standing rate minus its ceiling.
        "ra": 0, "rb": rise, "rc": base - rise * grace - ceiling,
        # Positive strictly inside the forecast congestion window.
        "pa": -1, "pb": 2 * center, "pc": radius * radius - center * center,
        # The first and last occupied hours each require a crew.
        "ma": 1, "mb": 1 - n, "mc": 0,
    }


def direct(params):
    n = params["n"]
    wagons = params["wagons"]
    grace = params["grace"]
    base = params["base"]
    rise = params["rise"]
    ceiling = params["ceiling"]
    extra = params["extra"]
    crew_fee = params["crew_fee"]
    ga = params["ga"]
    gb = params["gb"]
    gc = params["gc"]
    ra = params["ra"]
    rb = params["rb"]
    rc = params["rc"]
    pa = params["pa"]
    pb = params["pb"]
    pc = params["pc"]
    ma = params["ma"]
    mb = params["mb"]
    mc = params["mc"]
    return sum(
        wagons * (0 if ga*x*x + gb*x + gc < 0 else
                  (base + rise * (x - grace) if ra*x*x + rb*x + rc <= 0 else ceiling)
                  + (extra if pa*x*x + pb*x + pc > 0 else 0))
        + (crew_fee if ma*x*x + mb*x + mc == 0 else 0)
        for x in range(n)
    )
