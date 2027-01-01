"""Cost in cents to collect stacks of empty pallets from a row of warehouses.

Each successive warehouse is farther from the depot and returns more stacks.
The truck returns to the depot after each pickup. Even a partial load incurs
the full trip price for that warehouse. Handling is billed per stack.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.randint(12, 26)  # Whole stacks per truck.
    first = rng.randint(2, capacity - 1)
    growth = rng.randint(1, 5)
    handling = rng.randint(35, 95)
    base_trip = rng.randrange(2500, 6001, 100)
    distance_step = rng.randrange(75, 301, 25)

    # Adding capacity minus one rounds the positive stack count up.
    b = first + capacity - 1
    charges = (first * handling, growth * handling, base_trip, 0,
               distance_step, 0, 0, 0, 0, 0)
    return n, growth, b, capacity, charges


def direct(n, a, b, d, c):
    first = b - d + 1
    handling = c[1] // a
    base_trip, distance_step = c[2], c[4]
    total = 0
    for warehouse in range(n):
        stacks = first + warehouse * a
        full, left = divmod(stacks, d)
        trips = full + (1 if left else 0)
        price = base_trip + warehouse * distance_step
        total += handling * stacks + trips * price
    return total
