"""Count shipping boxes for a magazine club's welcome orders.

Each new member receives one copy of every issue in print. In month x
the catalog has issues + monthly * x editions and the club expects
orders + growth * x new members. Capacity is measured in copies per box.
Boxes cannot be shared between members, so round up the boxes per order
before multiplying by the number of orders. Sum over n months.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    source = (
        "sum((orders + growth * x) * ((issues + monthly * x + capacity - 1) "
        "// capacity) for x in range(n))"
    )
    params = {
        "n": n,
        "orders": rng.randint(12, 96),
        "growth": rng.randint(1, 12),
        "issues": rng.randint(2, 36),
        "monthly": rng.randint(1, 4),
        "capacity": rng.randint(6, 24),
    }
    return source, params


def direct(params):
    n = params["n"]
    orders = params["orders"]
    growth = params["growth"]
    issues = params["issues"]
    monthly = params["monthly"]
    capacity = params["capacity"]
    padding = capacity - 1
    total = 0
    for x in range(n):
        boxes = (issues + monthly * x + padding) // capacity
        total += (orders + growth * x) * boxes
    return total
