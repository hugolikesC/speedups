"""Compatible rear drivetrain rebuild quotes grouped by existing hub family."""

from random import Random


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 work orders")
    rng = Random(seed)
    hubs = (11, 11, 11, 24, 24, 35, 52, 78)
    splines = (1, 1, 2, 3)
    pulls = (10, 10, 20, 30)

    # Existing hub, housing run in decimetres, cents per minute, base fee.
    orders = []
    for _ in range(n):
        run = rng.randint(12, 24)
        rate = rng.choice((95, 110, 125, 150))
        base = 2500 + 5 * rate
        orders.append((rng.choice(hubs), run, rate, base))

    # In each stock table the final two fields are price in cents and
    # fitting minutes. The first two describe interfaces or extra charges.
    bodies = []
    for _ in range((n + 2) // 3):
        hub, spline = rng.choice(hubs), rng.choice(splines)
        cost = 100 * (rng.randint(28, 60) + 5 * spline)
        bodies.append((hub, spline, cost, rng.choice((10, 15, 20))))

    cassettes = []
    for _ in range(n):
        teeth = rng.choice((28, 30, 32, 34, 36, 40, 42, 46, 50))
        cost = 100 * (teeth + rng.randint(5, 40))
        cassettes.append((teeth, rng.choice(splines), cost, 5))

    derailleurs = []
    shifters = []
    for _ in range((n + 1) // 2):
        reach = rng.choice((32, 34, 36, 42, 46, 50))
        cost = 100 * (reach + rng.randint(15, 60))
        derailleurs.append((reach, rng.choice(pulls), cost, 15 if reach <= 36 else 20))
        clamp = rng.choice((0, 0, 500, 900))
        shifters.append((rng.choice(pulls), clamp, 100 * rng.randint(23, 68), 10))

    # Usable housing length, cents per decimetre, inner wire price, fit time.
    cables = []
    for _ in range((n + 3) // 4):
        length = rng.randint(14, 30)
        cables.append((length, rng.choice((30, 45, 60)), rng.choice((500, 800)), 10))

    tables = tuple(map(tuple, (orders, bodies, cassettes, derailleurs, shifters, cables)))
    edges = ((0, 0, "==", 0), (1, 1, "==", 1), (2, 0, "<=", 0),
             (3, 1, "==", 0), (0, 1, "<=", 0))

    parts = ("+", ("+", ("col", 0, 3), ("col", 4, 1)), ("col", 1, 2))
    minutes = ("col", 1, 3)
    for i in range(2, 6):
        parts = ("+", parts, ("col", i, 2))
        minutes = ("+", minutes, ("col", i, 3))
    housing = ("*", ("col", 0, 1), ("col", 5, 1))
    labor = ("*", ("col", 0, 2), minutes)
    return tables, edges, 0, ("+", ("+", parts, housing), labor)
