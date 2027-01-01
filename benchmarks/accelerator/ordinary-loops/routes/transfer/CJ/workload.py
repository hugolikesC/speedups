"""Invoice a growing series of orders for printed carton sleeves in cents.

Each shipment adds a fixed number of sleeves to the previous order size.
The supplier applies a negative per-sleeve credit to the entire shipment
that reaches the contract volume and to all later shipments. Order sizes,
the qualifying volume and the quoted prices vary by contract.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = 1000 * rng.randint(10, 50)
    increase = 500 * rng.randint(1, 8)
    threshold = 100000 * rng.randint(1, 15)
    price = rng.randint(8, 20)
    credit = -rng.randint(1, 4)
    return n, first, increase, threshold, price, credit


def total(n, first, increase, threshold, price, credit):
    invoice = 0
    for i in range(n):
        quantity = first + i * increase
        # Twice the cumulative quantity includes this shipment.
        if (i + 1) * (first + quantity) >= 2 * threshold:
            adjustment = credit
        else:
            adjustment = 0
        invoice += quantity * (price + adjustment)
    return invoice


def check(n, first, increase, threshold, price, credit):
    shipped = 0
    eligible = 0
    quantity = first
    for _ in range(n):
        shipped += quantity
        if shipped >= threshold:
            eligible += quantity
        quantity += increase
    return shipped * price + eligible * credit
