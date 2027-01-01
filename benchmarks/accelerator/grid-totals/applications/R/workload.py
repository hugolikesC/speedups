"""Total carrying distance weighted by mass over feasible planter kit orders.

A shop tests every mix of x starter kits and y split kits, counting each
mix once. Each boxed starter holds four pots and one tray. Each split kit
holds two pots with a tray apiece. Each box fills one shelf slot.

Workers carry boxes from the near edge of the shelf to the centres of
consecutive slots, starters first. With slot width 2h cm, the first x
distances sum to h*x² cm. Each split kit then travels an extra 2h*x cm
past the starters, giving h*y² + 2h*x*y cm for the second group. Multiplying
each distance sum by its box mass in kg gives the load-distance in kg cm.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    starters = max(width - 1, 0)
    splits = max(height - 1, 0)

    # Stock about half the combined maximum demand, rounding up to
    # whole items. Shelf space is tighter for a balanced order.
    pots = ((4 * starters + 2 * splits) * rng.randint(49, 54) + 99) // 100
    trays = ((starters + 2 * splits) * rng.randint(49, 54) + 99) // 100
    slots = ((starters + splits) * rng.randint(41, 48) + 99) // 100
    rules = ((4, 2, pots), (1, 2, trays), (1, 1, slots))

    h = rng.randint(15, 25)
    starter_kg = rng.randint(5, 7)
    split_kg = rng.randint(3, 4)
    c = (0, 0, 0, h * starter_kg, 2 * h * split_kg, h * split_kg, 0, 0, 0, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    (px, py, pots), (tx, ty, trays), (_, _, slots) = rules
    xx, xy, yy = c[3:6]
    total = 0
    for x in range(width):
        # Each additional box consumes all three resources, so the
        # tightest remaining limit ends the feasible part of this row.
        last = min((pots - px * x) // py, (trays - tx * x) // ty, slots - x)
        if last < 0:
            break
        starter_cost = xx * x * x
        extra = xy * x
        for y in range(height):
            if y > last:
                break
            total += starter_cost + y * (extra + yy * y)
    return total
