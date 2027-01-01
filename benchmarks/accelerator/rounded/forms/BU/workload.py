"""Price separate bus groups visiting successive trailheads along a hill road.

Each stop adds one kilometre and the next group has more hikers. Even
a partial load needs a full bus. The operator quotes cents per bus for
dispatch, mileage and a quadratic surcharge as the road steepens.
"""

import random as _random

SOURCE = (
    "sum(((hikers + extra*x + seats - 1)//seats) * "
    "(dispatch + perkm*(startkm + x) + climb*(startkm + x)**2) "
    "for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    return {
        "n": n,
        "hikers": rng.randint(18, 55),
        "extra": rng.randint(2, 9),
        "seats": rng.choice((22, 28, 32, 40)),
        "startkm": rng.randint(2, 7),
        "dispatch": rng.randint(3500, 6500),
        "perkm": rng.randint(140, 260),
        "climb": rng.randint(5, 18),
    }


def typed(params):
    seats = params["seats"]
    km, rate, hill = params["startkm"], params["perkm"], params["climb"]
    # Expand the price at distance km + x. Every term multiplies the bus count.
    fixed = params["dispatch"] + km * rate + hill * km**2
    linear = rate + 2 * km * hill
    c = (0, 0, fixed, 0, linear, 0, 0, hill, 0, 0)
    return params["n"], params["extra"], params["hikers"] + seats - 1, seats, c


def direct(params):
    group, km = params["hikers"], params["startkm"]
    extra, seats = params["extra"], params["seats"]
    base, rate, hill = params["dispatch"], params["perkm"], params["climb"]
    total = 0
    for _ in range(params["n"]):
        buses, remaining = divmod(group, seats)
        if remaining:
            buses += 1
        total += buses * (base + km * (rate + hill * km))
        group += extra
        km += 1
    return total
