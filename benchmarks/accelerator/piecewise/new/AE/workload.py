"""Projected day-pass revenue for a newly opened parking garage."""

from math import isqrt
from random import Random


def generate(seed, n):
    draw = Random(seed).randint
    bays = draw(120, 600)
    opening = draw(bays // 4, bays // 2)
    growth = draw(2, 9)
    regular = 100 * draw(10, 18)
    event = regular + 100 * draw(3, 9)
    discount = 50 * draw(2, 8)
    launch_days = draw(7, 21)
    first = n * draw(30, 45) // 100
    last = n * draw(50, 65) // 100

    demand = ("+", opening, ("*", growth, "x"))
    sold = ("if", "<", 0, growth, opening - bays, demand, bays)
    # The two roots are the first and last event dates, both included.
    tariff = ("if", "<=", 1, -first - last, first * last, event, regular)
    rebate = ("if", "<", 0, 1, -launch_days, -discount, 0)
    return n, ("*", sold, ("+", tariff, rebate))


def _terms(expr):
    _, sold, pricing = expr
    _, tariff, rebate = pricing
    opening, growth, bays = sold[5][1], sold[3], sold[6]
    together = -tariff[3]
    apart = isqrt(together * together - 4 * tariff[4])
    first, last = (together - apart) // 2, (together + apart) // 2
    return (opening, growth, bays, first, last, tariff[5], tariff[6],
            -rebate[4], rebate[5])


def direct(n, expr):
    opening, growth, bays, first, last, event, regular, launch_days, credit = _terms(expr)
    sold = opening
    revenue = 0
    for day in range(n):
        price = event if first <= day <= last else regular
        if day < launch_days:
            price += credit
        revenue += sold * price
        if sold < bays:
            sold += growth
            if sold > bays:
                sold = bays
    return revenue
