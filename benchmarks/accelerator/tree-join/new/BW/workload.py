"""Build a cooking school inventory review for a proposed class schedule."""

from random import Random


def _menu_steps(rng, menus, n):
    # Produce uses knives, peelers or graters. Grains and baking supplies
    # share sieves and scoops. Dairy and baking supplies share whisks.
    compatible = ((0, 1, 2), (3, 4, 5), (3, 4, 6), (4, 6, 7))
    catalog = min(192, 2 * menus + 2)
    cap = min(8, n // menus)
    for menu in range(menus):
        for _ in range(rng.randint(min(3, cap), cap)):
            ingredient = rng.randrange(catalog)
            tool = rng.choice(compatible[ingredient % len(compatible)])
            yield rng.choice((1, 1, 1, 2)), ingredient, tool, menu


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 scheduled classes")
    rng = Random(seed)
    repeats = rng.randint(12, 20)
    menus = (n + repeats - 1) // repeats
    choices = tuple(menu for menu in range(menus) for _ in range(rng.randint(1, 4)))
    weekdays = (0, 1, 2, 3, 4, 5, 5, 6, 6)

    # Teams, weekday, menu, session number.
    classes = tuple(
        (rng.randint(1, 2), rng.choice(weekdays), rng.choice(choices), session)
        for session in range(n)
    )
    # Portions per team, ingredient, utensil type, menu.
    steps = tuple(_menu_steps(rng, menus, n))
    ingredients = tuple(dict.fromkeys(row[1] for row in steps))
    tools = tuple(dict.fromkeys(row[2] for row in steps))

    # Review score, lot number within ingredient, ingredient, supplier.
    lot_cap = min(4, n // len(ingredients))
    lots = tuple(
        (rng.choice((1, 1, 1, 1, 1, 1, 0, -1)), lot, ingredient, rng.randrange(9))
        for ingredient in ingredients
        for lot in range(rng.randint(1, lot_cap))
    )
    # Availability, unit number within type, rack, utensil type.
    unit_cap = min(8, n // len(tools))
    utensils = tuple(
        (rng.choice((1, 1, 1, 1, 1, 1, 1, 0)), unit, rng.randrange(5), tool)
        for tool in tools
        for unit in range(rng.randint(min(2, unit_cap), unit_cap))
    )

    edges = ((0, 2, 3), (1, 1, 2), (1, 2, 3))
    return (classes, steps, lots, utensils), edges, 1
