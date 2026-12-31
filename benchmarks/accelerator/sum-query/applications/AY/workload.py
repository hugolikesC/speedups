"""Estimate on-site courier time for scheduled parcel locker rounds."""

from random import Random


SOURCE = "sum(duty[2] * (duty[3] + rider[3] + panel[1] + bank[2] * (rider[1] + panel[2]) + bank[3] * (rider[2] + panel[3])) for duty in duties for bank in lockers if bank[0] == duty[0] for rider in couriers if rider[0] == duty[1] for panel in controllers if panel[0] == bank[1])"


def direct(data):
    duties = data["duties"]
    lockers = data["lockers"]
    couriers = data["couriers"]
    controllers = data["controllers"]
    return sum(
        duty[2] * (duty[3] + rider[3] + panel[1]
                   + bank[2] * (rider[1] + panel[2])
                   + bank[3] * (rider[2] + panel[3]))
        for duty in duties
        for bank in lockers if bank[0] == duty[0]
        for rider in couriers if rider[0] == duty[1]
        for panel in controllers if panel[0] == bank[1]
    )


def _controller(rng, model):
    latch = rng.randint(2, 6)
    return model, rng.randint(4, 15), latch, latch + rng.randint(1, 4)


def _courier(rng, code):
    handling = rng.randint(5, 12)
    return code, handling, handling + rng.randint(3, 8), rng.randint(20, 50)


def _locker(rng, route, models):
    deliveries = rng.randint(2, 36)
    returns = rng.randint(0, deliveries // 3)
    return route, rng.randrange(models), deliveries, returns


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 locker banks")
    rng = Random(seed)
    routes = (n + 7) // 8
    models = min(n, rng.randint(3, 7))
    riders = (n + 5) // 6
    controllers = tuple(_controller(rng, j) for j in range(models))
    couriers = tuple(_courier(rng, j) for j in range(riders))
    lockers = tuple(_locker(rng, j // 8, models) for j in range(n))
    # A duty specifies a route, courier, run count and audit seconds per stop.
    duties = tuple((j % routes, rng.randrange(riders), rng.randint(1, 3),
                    rng.choice((0, 0, 0, 20, 45))) for j in range((n + 2) // 3))
    return {"duties": duties, "lockers": lockers,
            "couriers": couriers, "controllers": controllers}
