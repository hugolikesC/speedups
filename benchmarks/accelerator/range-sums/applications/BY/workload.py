"""Total millimetres of patch cable routed through an overhead tray."""


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("n must be an integer from 0 through 10**12")
    profile = seed * 1103515245
    top_lead = 200 + 25 * (profile & 7)
    tier_pitch = 100 + 10 * ((profile >> 5) & 7)
    panel_pitch = 450 + 25 * ((profile >> 11) & 7)

    # Within a tier, each right panel connects to every panel on its left.
    bounds = ((n,), (n, 0), (0, 0, 1))
    drop = ("+", top_lead, ("*", tier_pitch, ("var", 0)))
    separation = ("-", ("var", 1), ("var", 2))
    expr = ("+", ("*", 2, drop), ("*", panel_pitch, separation))
    return bounds, expr


def direct(bounds, expr):
    """Measure each cable once, using the generated panel layout."""
    tiers = bounds[0][0]
    panels = range(bounds[1][0])
    _, vertical, horizontal = expr
    _, ends, drop = vertical
    top_lead, tier_pitch = drop[1], drop[2][1]
    panel_pitch = horizontal[1]
    total = 0
    for tier in range(tiers):
        leads = ends * (top_lead + tier_pitch * tier)
        for right in panels:
            for left in range(right):
                total += leads + panel_pitch * (right - left)
    return total
