"""Estimate proofing time for proposed stamp and ink craft sets.

A planner tries x distinct stamp designs and y distinct ink colors, with
one representative kit per pair of counts. The dimensions include zero.
The assortment must offer enough choices in total and cap the number of
designs per color and colors per design. These rules require both items.
Packing one kit must also fit an assembly budget in whole seconds.

The proofing team labels each design and color, prints each design once
in each color and checks every ordered pair of different inks on a test
strip. The order matters because the upper ink may obscure the lower one.
The result is total proofing seconds across all qualifying kit sizes.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    designs_per_color = rng.randint(2, 4)
    colors_per_design = rng.randint(2, 4)
    fit_stamp = rng.randint(12, 21)
    pack_pad = rng.randint(24, 37)

    # Base both targets on the largest balanced assortment in stock.
    # This excludes excess inventory that the ratio limits cannot use.
    # Round the minimum up to a whole item and the budget down to a
    # whole second. Allow at least enough time for one of each item.
    designs = max(0, width - 1)
    colors = max(0, height - 1)
    x_cap = min(designs, designs_per_color * colors)
    y_cap = min(colors, colors_per_design * designs)
    variety_pct = rng.randint(18, 26)
    budget_pct = rng.randint(51, 68)
    minimum = max(2, ((x_cap + y_cap) * variety_pct + 99) // 100)
    full_time = fit_stamp * x_cap + pack_pad * y_cap
    budget = max(fit_stamp + pack_pad, full_time * budget_pct // 100)
    rules = ((-1, -1, -minimum),
             (1, -designs_per_color, 0),
             (-colors_per_design, 1, 0),
             (fit_stamp, pack_pad, budget))

    setup = rng.randint(30, 90)
    label_stamp = rng.randint(2, 5)
    label_pad = rng.randint(2, 5)
    swatch = rng.randint(5, 11)
    overlay = rng.randint(6, 12)
    # There are x*y swatches and y*(y-1) ordered overlays per kit.
    cost = (setup, label_stamp, label_pad - overlay, 0, swatch, overlay,
            0, 0, 0, 0)
    return width, height, rules, cost


def direct(width, height, rules, c):
    if width < 2 or height < 2:
        return 0
    variety, stamp_limit, pad_limit, assembly = rules
    minimum = -variety[2]
    designs_per_color = -stamp_limit[1]
    colors_per_design = -pad_limit[0]
    fit_stamp, pack_pad, budget = assembly
    setup, label_stamp, pad_term, _, swatch, overlay = c[:6]

    last_design_count = min(designs_per_color * (height - 1), budget // fit_stamp)
    total = 0
    for x in range(width):
        if x > last_design_count:
            break
        # Translate each limit once per design count. A partial group
        # of designs still needs a whole ink pad for the variety rule.
        need = max(minimum - x, (x + designs_per_color - 1) // designs_per_color)
        room = min(colors_per_design * x, (budget - fit_stamp*x) // pack_pad)
        if need > room or need >= height:
            continue
        fixed = setup + label_stamp*x
        per_color = pad_term + swatch*x
        for y in range(height):
            if y > room:
                break
            if y >= need:
                total += fixed + y*(per_color + overlay*y)
    return total
