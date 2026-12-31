"""Estimate the mass of stem offcuts from final bouquet assembly."""

from random import Random


SOURCE = "sum((order[2] - order[3]) * part[2] * grade[2] * (grade[1] - grade[3] - (vase[1] - vase[2] + vase[3] + part[3])) for order in orders for part in recipes if part[0] == order[0] for grade in grades if part[1] == grade[0] for vase in vases if vase[0] == order[1])"


def direct(data):
    orders = data["orders"]
    recipes = data["recipes"]
    grades = data["grades"]
    vases = data["vases"]
    return sum(
        (order[2] - order[3]) * part[2] * grade[2]
        * (grade[1] - grade[3] - (vase[1] - vase[2] + vase[3] + part[3]))
        for order in orders
        for part in recipes if part[0] == order[0]
        for grade in grades if part[1] == grade[0]
        for vase in vases if vase[0] == order[1]
    )


def generate(seed, n):
    """Build an order book with a featured bouquet and a small catalog."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    design_count = min(32, (n + 7) // 8)
    grade_count = min(40, (n + 3) // 4)
    vase_count = min(12, (n + 7) // 8)

    # Grade, delivered length, grams per metre, initial trim
    grades = tuple(
        (i, 500 + 50 * pick(5), 4 + pick(25), 10 + 5 * pick(5))
        for i in range(grade_count)
    )
    # Vase, internal depth, bottom clearance, height above rim
    vases = tuple(
        (i, 120 + 10 * pick(11), 5 + 5 * pick(3), 80 + 5 * pick(12))
        for i in range(vase_count)
    )
    # Design, grade, stems per bundle, height adjustment
    recipes = []
    for design in range(design_count):
        available = list(range(grade_count))
        parts = min(n // design_count, grade_count, 2 + pick(4))
        for _ in range(parts):
            grade_id = available.pop(pick(len(available)))
            recipes.append((design, grade_id, 1 + pick(7), 10 * (pick(10) - 4)))

    # Design, vase, booked bundles, cancelled bundles
    featured = pick(design_count)
    quantities = (1, 1, 1, 1, 2, 2, 3, 4, 6, 12)
    orders = []
    for i in range(n):
        if i < design_count:
            design = i
        elif pick(4) == 0:
            design = featured
        else:
            design = pick(design_count)
        booked = quantities[pick(len(quantities))]
        cancelled = 1 + pick(booked) if pick(10) == 0 else 0
        orders.append((design, pick(vase_count), booked, cancelled))
    return {
        "orders": tuple(orders),
        "recipes": tuple(recipes),
        "grades": grades,
        "vases": vases,
    }
