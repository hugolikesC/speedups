"""Budget the first n months of a workshop lease in cents.

The introductory price per square metre rises each month up to the
standard rate. The last increase can be a full step or half a step.
Floor area, rental rates and the fixed monthly service fee vary by lease.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    area = rng.randint(120, 1400)
    standard = rng.randrange(800, 2251, 25)
    increase = 2 * rng.randint(8, 24)
    discount = increase * rng.randint(2, 6) + rng.choice((0, increase // 2))
    initial = standard - discount
    service = 100 * rng.randint(150, 600)
    return n, area, initial, increase, standard, service


def total(n, area, initial, increase, standard, service):
    cost = 0
    for i in range(n):
        scheduled = initial + i * increase
        if scheduled < standard:
            price = scheduled
        else:
            price = standard
        cost += area * price + service
    return cost


def check(n, area, initial, increase, standard, service):
    # Start at full rent and deduct the decreasing monthly discounts.
    gap = standard - initial
    months = min(n, (gap + increase - 1) // increase)
    savings = months * gap - increase * months * (months - 1) // 2
    return n * (area * standard + service) - area * savings
