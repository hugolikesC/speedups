"""Estimate variation in exterior finish thickness on decorative barrels."""


SOURCE = "sum(order[2] * order[3] * ((panel[3] - panel[2]) * plan[2] - order[1]) * ((panel[3] - panel[2]) * plan[2] - order[1]) for order in orders for plan in plans if order[0] > plan[3] for panel in panels if panel[1] == plan[1])"


def direct(data):
    orders = data["orders"]
    plans = data["plans"]
    panels = data["panels"]
    return sum(
        order[2] * order[3]
        * ((panel[3] - panel[2]) * plan[2] - order[1])
        * ((panel[3] - panel[2]) * plan[2] - order[1])
        for order in orders
        for plan in plans if order[0] > plan[3]
        for panel in panels if panel[1] == plan[1]
    )


def generate(seed, n):
    """Produce orders, a treatment menu and single-coat test measurements."""
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")

    # A fixed integer sequence makes the synthetic measurements portable.
    state = seed & 0x7FFFFFFF

    def draw(bound):
        nonlocal state
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        return (state * bound) >> 31

    # Each fictional finish has a nominal build per coat in micrometres,
    # a first coat duration in hours and an increment per additional coat.
    finishes = ((22, 4, 4), (26, 8, 4), (34, 12, 8),
                (40, 16, 8), (30, 20, 12), (50, 24, 8))
    plans = []
    for code in range(min(n, 3 * len(finishes))):
        extra, finish = divmod(code, len(finishes))
        _, first, increment = finishes[finish]
        plans.append((code, finish, 1 + extra, first + extra * increment))

    deadlines = (12, 16, 20, 24, 24, 36, 48, 72)
    targets = (40, 50, 60, 75, 80, 90, 100, 120)
    quantities = (1, 2, 2, 4, 6, 8, 12)
    areas = (65, 92, 145, 180, 215)
    orders = []
    panels = []
    for serial in range(n):
        hours = deadlines[draw(len(deadlines))]
        target = targets[draw(len(targets))]
        barrels = quantities[draw(len(quantities))]
        area = areas[draw(len(areas))]
        orders.append((hours, target, barrels, area))

        # Rotate through the finish types as new witness panels are measured.
        finish = serial % len(finishes)
        before = 4000 + draw(501)
        increase = finishes[finish][0] + draw(11) - 5
        panels.append((serial, finish, before, before + increase))

    return {"orders": tuple(orders), "plans": tuple(plans), "panels": tuple(panels)}
