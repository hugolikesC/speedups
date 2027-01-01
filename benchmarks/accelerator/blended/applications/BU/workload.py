"""Budget greenhouse inventory work in staff-seconds over successive mornings.

A fixed number of seedling trays arrives each day. Staff log each occupied
rack, choosing between a clipboard and a scanner that needs daily setup.
During a scheduled survey they also inspect each tray. Some sites have a
separate overflow room to open and check. Long runs extrapolate arrivals
without removals.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.choice((12, 16, 20, 24))
    initial = rng.randint(capacity // 2, 2 * capacity)
    arrivals = rng.randint(2, 5)
    trays = ("+", initial, ("*", arrivals, "x"))

    # Choose setup time so scanning first saves time at exactly this rack count.
    threshold = rng.randint(4, 8)
    clipboard = rng.randint(24, 45)
    scan = rng.randint(5, 12)
    saving = clipboard - scan
    setup = (threshold - 1) * saving + rng.randint(1, saving - 1)
    logging = ("if", "y", ">=", 0, 1, -threshold,
               ("+", setup, ("*", scan, "y")), ("*", clipboard, "y"))

    # Survey dates satisfy (day - centre)^2 <= radius^2.
    centre = rng.randint(10, 28)
    radius = rng.randint(1, 4)
    survey = ("if", "x", "<=", 1, -2 * centre, centre**2 - radius**2,
              ("*", rng.randint(6, 18), trays), 0)

    overflow = 0
    if rng.randrange(2):
        room = threshold + rng.randint(3, 8)
        opening = rng.randint(35, 90)
        extra = rng.randint(8, 25)
        overflow = ("if", "y", ">", 0, 1, -room,
                    ("+", opening, ("*", extra, ("-", "y", room))), 0)

    # Count a partly filled rack as occupied.
    expr = ("+", logging, ("+", survey, overflow))
    return n, arrivals, initial + capacity - 1, capacity, expr


def direct(n, a, b, d, expr):
    """Compare both logging methods each morning and add the day's extra work."""
    _, logging, (_, survey, overflow) = expr
    _, setup, (_, scan, _) = logging[6]
    clipboard = logging[7][1]
    centre = -survey[4] // 2
    radius = isqrt(centre**2 - survey[5])
    per_tray = survey[6][1]
    if overflow:
        _, opening, (_, extra, (_, _, room)) = overflow[6]

    trays = b - d + 1
    total = 0
    for day in range(n):
        racks, partial = divmod(trays, d)
        if partial:
            racks += 1
        total += min(clipboard * racks, setup + scan * racks)
        if abs(day - centre) <= radius:
            total += per_tray * trays
        if overflow and racks > room:
            total += opening + extra * (racks - room)
        trays += a
    return total
