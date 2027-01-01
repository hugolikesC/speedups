"""Compare loading quotes for the front and back bays of a freight car.

The crew limits the difference in loaded kilograms between the bays. Each
bay has its own box weight. From the centre door, a trip to slot j takes
j steps each way, with slots numbered from one. The crew charges per box
and per step. Summing the quotes lets a planner compute an average over
all acceptable pairs of box counts.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    front_kg = rng.randint(5, 8)
    back_kg = front_kg + rng.randint(1, 3)
    full_kg = max(n - 1, 0) * front_kg + max(h - 1, 0) * back_kg
    tolerance_kg = full_kg * rng.randint(8, 13) // 100
    box_cents = rng.randint(12, 35)
    step_cents = rng.randint(1, 3)
    return n, h, front_kg, back_kg, tolerance_kg, box_cents, step_cents


def total(front_choices, back_choices, front_kg, back_kg, tolerance_kg, box_cents, step_cents):
    cents = 0
    for front in range(front_choices):
        for back in range(back_choices):
            if (
                front * front_kg <= back * back_kg + tolerance_kg
                and back * back_kg <= front * front_kg + tolerance_kg
            ):
                cents += box_cents * (front + back) + step_cents * (
                    front * (front + 1) + back * (back + 1)
                )
    return cents


def check(front_choices, back_choices, front_kg, back_kg, tolerance_kg, box_cents, step_cents):
    # Build each front quote by adding one round trip at a time.
    # The prefix at k includes all quotes for fewer than k boxes.
    prefix = [0]
    quote = 0
    for count in range(front_choices):
        prefix.append(prefix[-1] + quote)
        quote += box_cents + 2 * (count + 1) * step_cents

    cents = 0
    back_quote = 0
    for count in range(back_choices):
        weight = count * back_kg
        first = max(0, (weight - tolerance_kg + front_kg - 1) // front_kg)
        stop = min(front_choices, (weight + tolerance_kg) // front_kg + 1)
        if first < stop:
            cents += prefix[stop] - prefix[first] + (stop - first) * back_quote
        back_quote += box_cents + 2 * (count + 1) * step_cents
    return cents
