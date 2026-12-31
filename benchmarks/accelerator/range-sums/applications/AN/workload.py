"""Cut lengths for individual lamp leads on a stepped gallery display."""


def generate(seed, n):
    layout = (seed * 2654435761) & 0xFFFFFFFF
    allowance = 100 + 10 * (layout & 15)
    drop = 70 + 5 * ((layout >> 8) & 15)
    forward = 140 + 10 * ((layout >> 16) & 15)
    across = 115 + 5 * ((layout >> 24) & 31)

    # Tiers widen downwards. Each row adds one more illuminated position.
    bounds = ((n,), (1, 1), (1, 0, 1))
    tier_start = ("+", allowance, ("*", drop, ("var", 0)))
    row_start = ("+", tier_start, ("*", forward, ("var", 1)))
    lead = ("+", row_start, ("*", across, ("var", 2)))
    return bounds, lead


def direct(bounds, expr):
    _, row_start, sideways = expr
    _, tier_start, lengthwise = row_start
    _, allowance, vertical = tier_start
    drop, forward, across = vertical[1], lengthwise[1], sideways[1]
    tiers, rows, lamps = bounds
    total = 0
    for tier in range(tiers[0]):
        first = allowance + drop * tier
        for row in range(tier + rows[0]):
            start = first + forward * row
            for lamp in range(row + lamps[0]):
                total += start + across * lamp
    return total
