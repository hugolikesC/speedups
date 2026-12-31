"""Cash headroom for projector hire through a shared dispatch depot."""

from random import Random


def _catalog(rng, n):
    models = (n + 47) // 48
    units, plans = [], []
    per_model, extra = divmod((n + 7) // 8, models)
    for model in range(models):
        lumens = rng.choice((2500, 3000, 4000, 5000, 6000, 8000, 10000, 12000))
        packed_kg = lumens // 400 + rng.randint(3, 8)
        daily = 100 * (20 + lumens // 50)
        for _ in range(per_model + (1 if model < extra else 0)):
            # Identical units can be posted by different rental partners.
            price = daily + 500 * rng.randint(-2, 4)
            units.append((lumens, price, packed_kg, model))

        # Contract fee, covered model, premium per day, refundable hold.
        hold = 5000 * (2 + lumens // 1000)
        premium = 100 * (2 + lumens // 1000)
        plans.append((500, model, premium, hold))
        if rng.randrange(4):
            plans.append((1000, model, 3 * premium, hold // 4))
    return tuple(units), tuple(plans)


def _brief(rng):
    distance = rng.randint(2, 85)
    minimum = rng.choice((2000, 3000, 3000, 3500, 4000, 5000, 6000, 8000, 10000))
    days = rng.choice((1, 1, 1, 2, 2, 3, 5, 7))
    # The customer's authorization comes in increments of fifty dollars.
    allowance = (days * (20 + minimum // 40) + 2 * distance) // 50
    budget = 5000 * (allowance + minimum // 1000 + rng.randint(1, 7))
    return distance, minimum, days, budget


def _courier(rng):
    limit = rng.choice((10, 15, 20, 25, 30, 40, 50))
    callout = 100 * (10 + limit // 4 + rng.randint(0, 6))
    return callout, limit, rng.randrange(60, 151, 5), rng.choice((0, 15, 25, 40))


def generate(seed, n):
    """Build a catalog, rental enquiries, coverage plans and courier tariffs."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 hire enquiries")
    rng = Random(seed)
    units, plans = _catalog(rng, n)
    briefs = tuple(_brief(rng) for _ in range(n))
    couriers = tuple(_courier(rng) for _ in range((n + 95) // 96))
    edges = ((0, 0, ">=", 1), (0, 3, "==", 1), (0, 2, "<=", 1))

    daily = ("+", ("col", 0, 1), ("col", 2, 2))
    hire = ("*", ("col", 1, 2), daily)
    upfront = ("+", ("col", 2, 0), ("col", 2, 3))
    mileage = ("*", ("col", 1, 0), ("col", 3, 2))
    handling = ("*", ("col", 0, 2), ("col", 3, 3))
    delivery = ("+", ("col", 3, 0), ("+", mileage, handling))
    required = ("+", ("+", hire, upfront), ("*", 2, delivery))
    return (units, briefs, plans, couriers), edges, 3, ("-", ("col", 1, 3), required)
