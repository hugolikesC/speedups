"""Fleet mileage charges for separate return trips along a service road."""

from random import Random


def _terms(seed):
    rng = Random(seed)
    first_km = rng.randint(2, 12)
    dispatch = rng.randint(350, 850)
    regular = rng.randint(38, 62)
    reduced = regular - rng.randint(4, 11)
    rebate = rng.randint(650, 2200)
    share = rng.randint(30, 65)
    return first_km, dispatch, regular, reduced, rebate, share


def generate(seed, n):
    first, dispatch, regular, reduced, rebate, share = _terms(seed)
    planned_km = n * (2 * first + n - 1)
    target = (share * planned_km + 99) // 100
    distance = ("*", 2, ("+", first, "x"))
    # Mileage through trip x is (x + 1) * (2 * first + x).
    credit = ("if", ">=", 1, 2 * first + 1, 2 * first - target, rebate, 0)
    # Mileage before trip x is x * (2 * first + x - 1).
    usage = ("if", ">=", 1, 2 * first - 1, -target,
             ("*", reduced, distance),
             ("-", ("*", regular, distance), credit))
    return n, ("+", dispatch, usage)


def direct(n, expr):
    _, dispatch, usage = expr
    target = -usage[4]
    _, reduced, distance = usage[5]
    _, (_, regular, _), credit = usage[6]
    rebate = credit[5]
    first_trip = distance[1] * distance[2][1]
    total = 0
    for x in range(n):
        km = first_trip + 2 * x
        before = x * (first_trip + x - 1)
        if before >= target:
            total += dispatch + reduced * km
        else:
            total += dispatch + regular * km
            if before + km >= target:
                total -= rebate
    return total
