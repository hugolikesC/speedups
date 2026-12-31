"""Catalogue price total for build-your-own meal boxes."""

SOURCE = "sum(plan[3] + plan[2] * (main[3] + side[3] + dressing[2] * dressing[3]) for plan in plans for main in mains if main[1] == plan[1] for side in sides if side[1] != main[2] for dressing in dressings if side[2] == dressing[1])"


def direct(data):
    plans = data["plans"]
    mains = data["mains"]
    sides = data["sides"]
    dressings = data["dressings"]
    return sum(plan[3] + plan[2] * (main[3] + side[3] + dressing[2] * dressing[3]) for plan in plans for main in mains if main[1] == plan[1] for side in sides if side[1] != main[2] for dressing in dressings if side[2] == dressing[1])


def generate(seed, n):
    """Produce four independent product lists with a shared house range."""
    state = 1 + seed % 2147483646

    def draw(limit):
        nonlocal state
        state = 48271 * state % 2147483647
        return state * limit // 2147483647

    kitchens = (n + 4) // 5
    portions = (2, 2, 3, 4, 4, 6)
    staples = (0, 0, 0, 0, 1, 1, 1, 2, 3, 4)
    styles = (0, 0, 0, 0, 0, 1, 1, 1, 2, 3)
    plans, mains, sides, dressings = [], [], [], []
    for item in range(n):
        if item < 2:
            # House dishes feature rice and potato in opposite menu order.
            plan_site = main_site = 0
            main_staple, side_staple = item, 1 - item
            side_style = dressing_style = 0
        else:
            plan_site = min(draw(kitchens), draw(kitchens))
            main_site = draw(kitchens)
            main_staple = staples[draw(len(staples))]
            side_staple = staples[draw(len(staples))]
            side_style = styles[draw(len(styles))]
            dressing_style = styles[draw(len(styles))]

        sku = item + 1
        plans.append((sku, plan_site, portions[draw(len(portions))], 120 + 10 * draw(19)))
        mains.append((sku, main_site, main_staple, 450 + 25 * draw(21)))
        sides.append((sku, side_staple, side_style, 100 + 10 * draw(21)))
        dressings.append((sku, dressing_style, 15 + 5 * draw(4), 1 + draw(3)))

    return {"plans": tuple(plans), "mains": tuple(mains),
            "sides": tuple(sides), "dressings": tuple(dressings)}
