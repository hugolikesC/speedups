"""Plated food mass for a set-menu catering kitchen."""

SOURCE = "sum(dish[2] * ((order[1] + order[3]) * portion[1] + order[2] * portion[2]) for order in orders for dish in dishes if dish[0] == order[0] for portion in portions if portion[0] == dish[1])"


def direct(data):
    orders = data["orders"]
    dishes = data["dishes"]
    portions = data["portions"]
    return sum(
        dish[2] * ((order[1] + order[3]) * portion[1] + order[2] * portion[2])
        for order in orders
        for dish in dishes if dish[0] == order[0]
        for portion in portions if portion[0] == dish[1]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected between 1 and 8192 orders")
    state = (seed + 7841) % 2147483647 or 1

    def draw(limit):
        nonlocal state
        state = (16807 * state) % 2147483647
        return (state * limit) // 2147483647

    # Each recipe has a base and possibly a filling and a garnish.
    portions = []
    recipe_count = 0
    while len(portions) < n:
        parts = min(1 + draw(3), n - len(portions))
        for part in range(parts):
            unit = (10, 2, 1)[part] + draw((11, 5, 2)[part])
            portions.append((recipe_count, 6 * unit, (3 + draw(3)) * unit, part))
        recipe_count += 1

    # A menu lists distinct recipes, with two pieces for some dishes.
    dishes = []
    menu_count = 0
    while len(dishes) < n:
        remaining = n - len(dishes)
        slots = min(2 + draw(3), recipe_count, remaining)
        if recipe_count >= 3 and remaining == slots + 1:
            # Avoid leaving just one dish for the next menu.
            slots = 3 if slots == 2 else slots - 1
        chosen = []
        for slot in range(slots):
            recipe = draw(recipe_count - slot)
            for used in sorted(chosen):
                if used <= recipe:
                    recipe += 1
            chosen.append(recipe)
            pieces = 2 if draw(5) == 0 else 1
            dishes.append((menu_count, recipe, pieces, slot))
        menu_count += 1

    # Every listed menu has a booking. Lower numbered menus are popular.
    orders = []
    for number in range(n):
        menu = number if number < menu_count else min(draw(menu_count), draw(menu_count))
        regular = 1 + draw(24)
        small = draw(9)
        staff = draw(3) if regular >= 10 else 0
        orders.append((menu, regular, small, staff))
    return {"orders": tuple(orders), "dishes": tuple(dishes), "portions": tuple(portions)}
