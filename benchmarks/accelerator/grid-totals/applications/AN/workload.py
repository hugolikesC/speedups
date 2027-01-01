"""Total preparation time for a synthetic range of panel sample kits.

A showroom trials one kit of each feasible size. The kit at (x, y) contains
x + 1 panel samples and y + 1 connector samples, all distinct within each
category. Staff set up each kit, label each sample and record a fit check
for every panel and connector pairing. The result is in staff seconds.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)

    # Provide at least one connector per group of panels and limit the
    # connector count to a multiple of half the panel count.
    group = rng.randint(2, 4)
    per_two = rng.randint(3, 5)

    # A case already has space for the first panel and connector. The
    # remaining depth (mm) and payload (g) are fractions of what would be
    # needed to show all additional samples in a single kit.
    panel_mm = rng.randint(40, 80)
    connector_mm = rng.randint(6, 12)
    panel_g = rng.randrange(80, 181, 10)
    connector_g = rng.randrange(240, 421, 10)
    panels = max(0, width - 1)
    connectors = max(0, height - 1)
    depth = (panel_mm * panels + connector_mm * connectors) * rng.randint(60, 78) // 100
    payload = (panel_g * panels + connector_g * connectors) * rng.randint(60, 78) // 100
    rules = (
        (1, -group, group - 1),
        (-per_two, 2, per_two - 2),
        (panel_mm, connector_mm, depth),
        (panel_g, connector_g, payload),
    )

    setup = rng.randint(60, 120)
    panel_label = rng.randint(15, 30)
    connector_label = rng.randint(6, 18)
    fit = rng.randint(20, 50)
    c = (
        setup + panel_label + connector_label + fit,
        panel_label + fit, connector_label + fit,
        0, fit, 0, 0, 0, 0, 0,
    )
    return width, height, rules, c


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    (_, neg_group, _), (neg_ratio, two, allowance), depth, payload = rules
    group = -neg_group
    panel_mm, connector_mm, spare_mm = depth
    panel_g, connector_g, spare_g = payload
    base, panel, connector, _, fit = c[:5]
    total = 0
    for x in range(width):
        # ceil((x + 1) / group) - 1 is the minimum extra connector count.
        first = x // group
        last = min((spare_mm - panel_mm * x) // connector_mm,
                   (spare_g - panel_g * x) // connector_g)
        # More panels can only raise the minimum and reduce spare capacity.
        if first >= height or first > last:
            break
        last = min(last, (allowance - neg_ratio * x) // two)
        fixed = base + panel * x
        step = connector + fit * x
        for y in range(height):
            if y > last:
                break
            if y >= first:
                total += fixed + step * y
    return total
