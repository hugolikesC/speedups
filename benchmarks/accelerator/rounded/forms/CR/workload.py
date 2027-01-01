"""Sold-out ticket revenue in cents for a theatre with widening rows.

Each row has a fixed percentage of seats reserved for members, rounded
to the nearest seat with halves up. Each member receives a fixed discount.
"""

import random


SOURCE = (
    "sum(price*(front + step*x) - discount*((2*percent*(front + step*x) + 100)"
    "//200) for x in range(n))"
)


def generate(seed, n):
    rng = random.Random(seed)
    return {
        "n": n,
        "front": rng.randint(12, 28),
        "step": rng.randint(1, 3),
        "percent": rng.randint(10, 40),
        "price": rng.randint(1600, 6000),
        "discount": rng.randint(200, 1200),
    }


def typed(params):
    front, step = params["front"], params["step"]
    # For h hundredths of a seat, rounding half up gives (2*h + 100)//200.
    twice = 2 * params["percent"]
    a, b = twice * step, twice * front + 100
    # Charge all seats at full price, then deduct one discount per member.
    price = params["price"]
    c = (price * front, price * step, -params["discount"], 0, 0, 0, 0, 0, 0, 0)
    return params["n"], a, b, 200, c


def direct(params):
    seats, step = params["front"], params["step"]
    percent, price = params["percent"], params["price"]
    member_price = price - params["discount"]
    revenue = 0
    for _ in range(params["n"]):
        members, fraction = divmod(seats * percent, 100)
        if fraction >= 50:
            members += 1
        revenue += (seats - members) * price + members * member_price
        seats += step
    return revenue
