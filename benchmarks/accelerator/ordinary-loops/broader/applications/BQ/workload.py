"""Count corrective stock movements for a warehouse picking shelf.

Each signed change is a receipt or a pick in individual items. After each
change, staff top up the shelf to its reserve or divert excess to overflow
storage. The answer counts items moved in both kinds of adjustment, so a
top-up and a later diversion both contribute to the workload.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    reserve = rng.randint(6, 30)
    capacity = 12 * rng.randint(6, 16)
    opening = rng.randint(reserve, capacity)
    changes = []
    for _ in range(n):
        if rng.randrange(5) == 0:
            changes.append(12 * rng.randint(1, 4))  # Receipts arrive in cases.
        else:
            changes.append(-rng.randint(1, 14))
    return opening, reserve, capacity, changes


def total(opening, reserve, capacity, changes):
    stock = opening
    adjusted = 0
    for change in changes:
        stock += change
        if stock < reserve:
            adjusted += reserve - stock
            stock = reserve
        elif stock > capacity:
            adjusted += stock - capacity
            stock = capacity
    return adjusted


def check(opening, reserve, capacity, changes):
    # Find how much of each requested movement the shelf can accommodate.
    stock = opening
    moved = 0
    for requested in changes:
        feasible = min(capacity - stock, max(reserve - stock, requested))
        moved += abs(requested - feasible)
        stock += feasible
    return moved
