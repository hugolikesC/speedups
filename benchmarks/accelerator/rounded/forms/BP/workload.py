"""Banquet seating plan scored over events with steadily rising attendance.

Book the nearest whole number of tables, rounding ties up. Staff can add or
remove chairs. Each table costs setup points and the disruption penalty grows
with the square of the number of chairs moved.
"""

import random as _random


SOURCE = (
    "sum(setup*((growth*x + initial + half)//seats) + "
    "penalty*(seats*((growth*x + initial + half)//seats) - initial - growth*x)**2 "
    "for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    seats = rng.choice((6, 8, 10, 12))
    return dict(n=n, seats=seats, half=seats // 2, initial=rng.randint(36, 210),
                growth=rng.randint(1, 5), setup=rng.randint(30, 80),
                penalty=rng.randint(1, 10))


def typed(params):
    seats, start, step = params["seats"], params["initial"], params["growth"]
    p = params["penalty"]
    # Expand p*(seats*y - start - step*x)^2 and add setup*y.
    # Even the constant term is at most 10*210^2 points.
    c = (p * start * start, 2 * p * start * step,
         params["setup"] - 2 * p * seats * start, p * step * step,
         -2 * p * seats * step, p * seats * seats, 0, 0, 0, 0)
    return params["n"], step, start + params["half"], seats, c


def direct(params):
    guests, growth = params["initial"], params["growth"]
    seats, half = params["seats"], params["half"]
    setup, penalty = params["setup"], params["penalty"]
    score = 0
    for _ in range(params["n"]):
        tables = (guests + half) // seats
        moved = guests - seats * tables
        score += setup * tables + penalty * moved * moved
        guests += growth
    return score
