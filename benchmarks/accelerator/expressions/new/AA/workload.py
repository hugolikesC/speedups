"""Screen two-block production schedules at a reservoir turbine station."""

from random import Random


def _schedule(rng):
    low = rng.randrange(10, 86, 5)
    high = rng.randrange(low, 151, 5)
    energy = 18 * low + 6 * high
    return low, high, energy, rng.randint(4, 16)


def _water(rng, day):
    # Daily usable release in electrical MWh and value of holding one MWh.
    supply = rng.randrange(600, 2761, 30)
    storage_price = (3000 - supply) // 40 + rng.randint(1, 12)
    return supply, day, storage_price, rng.randint(0, 4)


def _prices(rng, forecast):
    _, day, storage_price, _ = forecast
    low = 15 + storage_price // 2 + rng.randint(-40, 25)
    high = low + rng.randint(20, 95)
    return day, low, high, rng.randint(1, 3)


def _fleet(rng):
    units = rng.choice((3, 4, 5, 5, 6, 6, 6, 6))
    capacity = units * rng.choice((20, 22, 24, 25, 25))
    return units, capacity, rng.randint(3, 9), rng.randrange(80, 251, 10)


def _value():
    low, high, energy, ramp = (("col", 0, i) for i in range(4))
    supply, _, credit, release = (("col", 1, i) for i in range(4))
    _, low_price, high_price, commission = (("col", 2, i) for i in range(4))
    units, _, running, startup = (("col", 3, i) for i in range(4))
    base_sales = ("*", 18, ("*", low, low_price))
    peak_sales = ("*", 6, ("*", high, high_price))
    stored = ("*", ("-", supply, energy), credit)
    rates = ("+", release, ("+", commission, running))
    start_and_ramp = ("+", ("*", units, startup), ("*", ("-", high, low), ramp))
    receipts = ("+", ("+", base_sales, peak_sales), stored)
    return "-", receipts, ("+", ("*", energy, rates), start_and_ramp)


def generate(seed, n):
    """Return scenarios and the query grouped by peak megawatts."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    plans = tuple(_schedule(rng) for _ in range(n))
    forecasts = tuple(_water(rng, day) for day in range((n + 2) // 3))
    prices = tuple(_prices(rng, forecasts[i // 3]) for i in range(n))
    fleets = tuple(_fleet(rng) for _ in range((n + 3) // 4))
    tables = plans, forecasts, prices, fleets
    edges = ((0, 2, "<=", 0), (1, 1, "==", 0), (0, 1, "<=", 1))
    return tables, edges, 1, _value()
