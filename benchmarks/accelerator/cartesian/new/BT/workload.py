"""Estimate stranded single seats across candidate theatre layouts."""

from random import Random


def _venue(rng):
    # Each tier contains uniform runs separated by aisles or row ends.
    sections = rng.choice((1, 2, 2, 3))
    width = rng.randrange(8, 17)
    front = sections * rng.randrange(6, 16)
    rear = sections * rng.randrange(10, 26)
    return front, width, rear, width + rng.randrange(-1, 4)


def _production(rng):
    # Remove whole runs for equipment and trim seats from the remaining ends.
    cameras = rng.choice((0, 1, 1, 2))
    side_space = rng.choice((0, 0, 1, 2))
    front_closed = cameras + rng.randrange(2)
    rear_closed = cameras + 1 + rng.randrange(3)
    front_trim = side_space + rng.randrange(2)
    rear_trim = rng.randrange(side_space + 1)
    return front_closed, front_trim, rear_closed, rear_trim


def _sales(rng):
    demand = rng.randrange(38, 101)
    retention = rng.randrange(90, 101)
    front_sales = min(100, demand + rng.randrange(16))
    rear_sales = demand - rng.randrange(12)
    front_kept = min(100, retention + rng.randrange(5))
    rear_kept = retention - rng.randrange(4)
    return front_sales, front_kept, rear_sales, rear_kept


def _tier(k):
    runs = ("-", ("col", 0, k), ("col", 1, k))
    width = ("-", ("col", 0, k + 1), ("col", 1, k + 1))
    taken = ("*", ("col", 2, k), ("col", 2, k + 1))
    vacant = ("-", 10_000, taken)
    # Each edge has one neighbour. Every interior seat has two.
    neighbours = ("+", 20_000, ("*", ("-", width, 2), taken))
    return ("*", ("*", runs, vacant), ("*", taken, neighbours))


def generate(seed, n):
    """Return the inputs for the expected number of isolated vacancies."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 sales scenarios")
    rng = Random(seed)
    venues = tuple(_venue(rng) for _ in range((n + 7) // 8))
    productions = tuple(_production(rng) for _ in range((n + 63) // 64))
    forecasts = tuple(_sales(rng) for _ in range(n))
    return (venues, productions, forecasts), ("+", _tier(0), _tier(2))
