"""Two night shift estimates for a ski area's grooming desk, both in seconds."""

from random import Random as _Random


def _haul(seed, n):
    rng = _Random(seed)
    # Ten-metre sections share a snow stockpile at the trailhead.
    # The heavily worn crossing straddles the service gate.
    start = n * rng.randint(18, 35) // 100
    stop = (n * rng.randint(65, 82) + 99) // 100
    gate = n * rng.randint(40, 60) // 100
    normal = rng.randint(1, 3)
    worn = normal + rng.randint(1, 3)
    first = rng.randint(65, 140)
    travel = rng.randint(6, 12)
    delay = rng.randint(12, 32)
    return start, stop, gate, normal, worn, first, travel, delay


def curve(seed, n):
    """Haul replacement snow with extra loads through a worn crossing."""
    start, stop, gate, normal, worn, first, travel, delay = _haul(seed, n)
    loads = ("if", "<", 0, 1, -start, normal,
             ("if", "<", 0, 1, -stop, worn, normal))
    # The first round trip includes loading and tipping. Crossing the
    # service gate adds a fixed delay on each trip to a section beyond it.
    trip = ("+", ("+", first, ("*", travel, "x")),
            ("if", ">=", 0, 1, -gate, delay, 0))
    return n, ("*", loads, trip)


def curve_direct(seed, n):
    """Move along the trail, updating the round trip time at each section."""
    start, stop, gate, normal, worn, trip, travel, delay = _haul(seed, n)
    total = 0
    for section in range(n):
        if section == gate:
            trip += delay
        loads = worn if start <= section < stop else normal
        total += trip * loads
        trip += travel
    return total


def _netting(seed):
    rng = _Random(seed + 1)
    # Each successive training lane is longer and farther from the shed.
    first = rng.randint(30, 90)
    growth = rng.randint(2, 7)
    roll = 5 * rng.randint(3, 6)
    carry = rng.randint(20, 50)
    walk = rng.randint(5, 15)
    join = rng.randint(10, 25)
    install = rng.randint(3, 8)
    return first, growth, roll, carry, walk, join, install


def rounded(seed, n):
    """Stage and install whole rolls of boundary netting for training lanes."""
    first, growth, roll, carry, walk, join, install = _netting(seed)
    # Round each lane's metres up to whole rolls. A lane using y rolls
    # needs y carrying trips, y-1 joins and installation along its length.
    c = (install * first - join, install * growth, carry + join, 0,
         walk, 0, 0, 0, 0, 0)
    return n, growth, first + roll - 1, roll, c


def rounded_direct(seed, n):
    """Count rolls and joins independently for each lane."""
    length, growth, roll, trip, walk, join, install = _netting(seed)
    total = 0
    for _ in range(n):
        full, tail = divmod(length, roll)
        rolls = full + (tail != 0)
        total += length * install + rolls * trip + (rolls - 1) * join
        length += growth
        trip += walk
    return total
